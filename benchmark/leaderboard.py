"""Unified Polyglot leaderboard from the tracked slim runs (benchmark/runs_slim).

One benchmark, three slices, per-call metric = strict all-pass (every expected field correct,
correct next action, exactly one submission on the final turn; revenue slice: CRM-state all_pass):
  exact     Hard v3 + v3b (+ v4 when present), headline exclusions from each dataset's analysis.json
  semantic  Hard v2
  revenue   revenue_state CRM slice
Headline score = mean all-pass over all trial-1 voice calls in all slices. Wilson 95% intervals.
Only systems with complete coverage are ranked; text control is a separate non-voice row.

    python -m benchmark.leaderboard [--runs benchmark/runs_slim] [--out benchmark/leaderboard]
"""
import argparse
import json
import math
from pathlib import Path

from benchmark import full_run as fr
from benchmark import hard_report as rep
from benchmark import revenue_state as rs
from benchmark.hard_run import VARIANTS, hard_dataset, api

ROOT = Path(__file__).resolve().parent
SLICES = (("exact", ("hard_v3", "hard_v3b", "hard_v4")), ("semantic", ("hard",)), ("revenue", ("revenue_state",)))


def wilson(k, n, z=1.96):
    if n == 0: return None
    p = k/n
    d = 1+z*z/n
    c = (p+z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return max(0.0, c-h), min(1.0, c+h)


def cell(k, n, with_n=True):
    if n == 0: return "-"
    lo, hi = wilson(k, n)
    return f"{k/n:.3f} [{lo:.2f}, {hi:.2f}]"+(f" n={n}" if with_n else "")


def revenue_rows(runs):
    ids = [c["id"] for c in rs.revenue_cases(hard_dataset())]
    current = {(c, v): [api.sha((rs.AUDIO/c/v/f"{i}.wav").read_bytes()) for i in range(3)]
               for c in ids for v in VARIANTS}
    out = []
    for p in sorted(runs.glob("*/*/*/result.json")):
        r = json.loads(p.read_text())
        if r.get("audio_hashes") != current.get((r["case_id"], r["variant"])): continue
        out.append({"slice": "revenue", "dataset": "revenue_state", "trial": 1, "system": r["system"], "case_id": r["case_id"],
                    "variant": r["variant"], "ok": r["status"] == "ok", "all_pass": bool(r.get("all_pass"))})
    return out, len(ids)*len(VARIANTS)


def hard_rows(runs_root, sl, datasets):
    out, expected = [], {}
    for ds in datasets:
        runs = runs_root/ds
        if not runs.exists(): continue
        cases = rep.dataset_dir(runs)/"cases.json"
        data = json.loads(cases.read_text())
        excl = set(rep.analysis_config(runs).get("headline_exclude_phenomena") or [])
        keep = [c for c in data["cases"] if not excl & set(c["phenomena"])]
        expected[ds] = len(keep)*len(VARIANTS)
        for r in rep.collect(runs):
            if r["_excluded"]: continue
            out.append({"slice": sl, "dataset": ds, "trial": r["trial"], "system": r["system"], "case_id": r["case_id"],
                        "variant": r["variant"], "ok": r["status"] == "ok",
                        "all_pass": r["status"] == "ok" and bool(r["all_pass"])})
    return out, expected


def build(runs_root):
    rows, expected = [], {}
    for sl, datasets in SLICES:
        if sl == "revenue":
            r, n = revenue_rows(runs_root/"revenue_state") if (runs_root/"revenue_state").exists() else ([], 0)
            rows += r; expected[("revenue", "revenue_state")] = n
        else:
            r, e = hard_rows(runs_root, sl, datasets)
            rows += r
            expected.update({(sl, ds): n for ds, n in e.items()})
    systems = sorted({r["system"] for r in rows})
    voice = [s for s in systems if not rep.is_text(s)]
    text = [s for s in systems if rep.is_text(s)]
    slices = [sl for sl, _ in SLICES]
    ds_all = sorted({r["dataset"] for r in rows if r["slice"] == "exact"})
    need = {sl: sum(n for (s2, _), n in expected.items() if s2 == sl) for sl in slices}

    def sel(s, sl=None, v=None, ds=None):
        return [r for r in rows if r["system"] == s and r["ok"] and r["trial"] == 1
                and (sl is None or r["slice"] == sl) and (ds is None or r["dataset"] == ds)
                and (v is None or r["variant"] == v)]

    def stats(s, sl=None, v=None, ds=None):
        rs_ = sel(s, sl, v, ds)
        return sum(r["all_pass"] for r in rs_), len(rs_)

    def robust(s, sl=None, ds=None):
        """Cases passing strict all-pass in ALL four conditions (complete quadruples only)."""
        by = {}
        for r in sel(s, sl, None, ds): by.setdefault((r["dataset"], r["case_id"]), {})[r["variant"]] = r["all_pass"]
        full = [v for v in by.values() if len(v) == len(VARIANTS)]
        return sum(all(v.values()) for v in full), len(full)

    def coverage(s):
        want = sum(need.values()) if not rep.is_text(s) else need["exact"]+need["semantic"]
        got = sum(len(sel(s, sl)) for sl in slices if not (rep.is_text(s) and sl == "revenue"))
        return got, want

    summary = {}
    for s in systems:
        got, want = coverage(s)
        k, n = stats(s)
        summary[s] = {"kind": "text" if rep.is_text(s) else "voice", "coverage_ok": got, "coverage_expected": want,
                      "complete": got == want, "all_pass": k, "n": n,
                      "score": k/n if n else None, "ci95": wilson(k, n),
                      "robust": dict(zip(("k", "n"), robust(s))),
                      "robust_slices": {sl: dict(zip(("k", "n"), robust(s, sl))) for sl in slices},
                      "datasets": {d: {"call": dict(zip(("k", "n"), stats(s, None, None, d))),
                                       "robust": dict(zip(("k", "n"), robust(s, None, d)))} for d in ds_all},
                      "slices": {sl: dict(zip(("k", "n"), stats(s, sl))) for sl in slices},
                      "variants": {v: dict(zip(("k", "n"), stats(s, None, v))) for v in VARIANTS}}
    ranked = sorted((s for s in voice if summary[s]["complete"]),
                    key=lambda s: (-summary[s]["robust"]["k"]/max(summary[s]["robust"]["n"], 1), -summary[s]["score"]))
    partial = [s for s in voice if not summary[s]["complete"]]
    L = ["# Polyglot unified leaderboard", "",
         "One benchmark, three slices. Per-call metric = **strict all-pass** (every expected field correct, "
         "correct next action, exactly one submission on the final turn; revenue slice: final CRM state all-pass). "
         "Primary score = language-robust pass (case passes in all four conditions); secondary = mean per-call all-pass over trial-1 voice calls. "
         "Intervals are Wilson 95%. Only complete-coverage systems are ranked.", "",
         "Slices: " + "; ".join(f"**{sl}** = {', '.join(ds for (s2, ds) in expected if s2 == sl)} "
                                f"({need[sl]} calls/system)" for sl in slices), ""]
    ex = [rep.analysis_config(runs_root/d).get("headline_exclude_phenomena") for d in ("hard_v3", "hard_v3b", "hard_v4")
          if (runs_root/d).exists()]
    excl = sorted({p for e in ex if e for p in e})
    if excl:
        L += [f"Exact slice excludes only cases tagged `{'`, `'.join(excl)}` (design decision from each dataset's "
              "`analysis.json`; the date-anchor confound is explained in `benchmark/hard_v3_results/REPORT.md`).", ""]
    L += ["## Leaderboard (voice systems, ranked by Polyglot score)", "",
          "**Polyglot score** = fraction of cases passed in ALL four conditions (english, mixed, intra, native) with strict "
          "all-pass (n = cases). Per-call all-pass (n = calls) is the secondary column.", "",
          "| rank | system | coverage | Polyglot score (language-robust) [95% CI] | n cases | per-call all-pass [95% CI] | n calls |",
          "|---|---|---|---|---|---|---|"]
    for i, s in enumerate(ranked+partial, 1):
        m = summary[s]
        rank = i if s in ranked else "unranked (partial)"
        L.append(f"| {rank} | {s} | {m['coverage_ok']}/{m['coverage_expected']} | "
                 f"{cell(m['robust']['k'], m['robust']['n'], False)} | {m['robust']['n']} | "
                 f"{cell(m['all_pass'], m['n'], False)} | {m['n']} |")
    cols = slices+[f"exact:{d}" for d in ds_all]
    L += ["", "## Language-robust pass by slice (cases passing all four conditions; [95% CI] n=cases)", "",
          "| system | "+" | ".join(cols)+" |", "|---|"+"---|"*len(cols)]
    for s in voice+text:
        cells = [cell(summary[s]["robust_slices"][c]["k"], summary[s]["robust_slices"][c]["n"]) for c in slices]
        cells += [cell(summary[s]["datasets"][d]["robust"]["k"], summary[s]["datasets"][d]["robust"]["n"]) for d in ds_all]
        L.append(f"| {s}{' (text, non-voice)' if rep.is_text(s) else ''} | "+" | ".join(cells)+" |")
    L += ["", "## Per-call all-pass by slice ([95% CI] n=calls)", "", "| system | "+" | ".join(cols)+" |", "|---|"+"---|"*len(cols)]
    for s in voice+text:
        cells = [cell(summary[s]["slices"][c]["k"], summary[s]["slices"][c]["n"]) for c in slices]
        cells += [cell(summary[s]["datasets"][d]["call"]["k"], summary[s]["datasets"][d]["call"]["n"]) for d in ds_all]
        L.append(f"| {s}{' (text, non-voice)' if rep.is_text(s) else ''} | "+" | ".join(cells)+" |")
    # pass^k on the exact slice
    L += ["", "## Exact slice: pass@1 vs pass^k over repeated trials", "",
          "> Per dataset, only trials complete for every case count (k shown). pass^k = fraction of case x variant calls "
          "that pass strict all-pass in ALL k trials; mean = average pass rate over the k trials; pass@1 = trial 1 on the same calls.", "",
          "| system | dataset | k | n calls | pass@1 | mean over k trials | pass^k |", "|---|---|---|---|---|---|---|"]
    passk = {}
    for s in voice+text:
        for d in ds_all:
            mine = [r for r in rows if r["system"] == s and r["dataset"] == d and r["ok"]]
            want = expected.get(("exact", d), 0)
            trials = sorted({r["trial"] for r in mine})
            good = [t for t in trials if sum(1 for r in mine if r["trial"] == t) == want]
            if len(good) < 2 or 1 not in good: continue
            cube = {}
            for r in mine:
                if r["trial"] in good: cube.setdefault((r["case_id"], r["variant"]), {})[r["trial"]] = r["all_pass"]
            cube = {k: v for k, v in cube.items() if len(v) == len(good)}
            n = len(cube); p1 = sum(v[1] for v in cube.values()); allk = sum(all(v.values()) for v in cube.values())
            mean = sum(sum(v.values()) for v in cube.values())/(n*len(good))
            passk[f"{s}/{d}"] = {"k": len(good), "n": n, "pass_at_1": p1/n, "mean": mean, "pass_k": allk/n}
            L.append(f"| {s}{' (text)' if rep.is_text(s) else ''} | {d} | {len(good)} | {n} | {p1/n:.3f} | {mean:.3f} | {allk/n:.3f} |")
    L += ["", "## By condition (pooled over slices; all-pass [95% CI] n)", "",
          "| system | "+" | ".join(VARIANTS)+" |", "|---|"+"---|"*len(VARIANTS)]
    for s in voice+text:
        L.append(f"| {s}{' (text, non-voice)' if rep.is_text(s) else ''} | "
                 + " | ".join(cell(summary[s]['variants'][v]['k'], summary[s]['variants'][v]['n']) for v in VARIANTS) + " |")
    L += ["", "## Slice x condition (all-pass k/n)", "", "| system | slice | "+" | ".join(VARIANTS)+" |",
          "|---|---|"+"---|"*len(VARIANTS)]
    for s in voice+text:
        for sl in slices:
            if rep.is_text(s) and sl == "revenue": continue
            L.append(f"| {s} | {sl} | "+" | ".join("{}/{}".format(*stats(s, sl, v)) for v in VARIANTS)+" |")
    if text:
        L += ["", "> Text-control rows are a non-voice diagnostic (gold caller text, clean text only, no revenue slice); "
                  "they are excluded from the ranking."]
    return "\n".join(L)+"\n", {"expected": {f"{a}/{b}": n for (a, b), n in expected.items()}, "systems": summary,
                               "pass_k": passk, "ranked": ranked, "unranked_partial": partial}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runs", type=Path, default=ROOT/"runs_slim")
    p.add_argument("--out", type=Path, default=ROOT/"leaderboard")
    a = p.parse_args()
    text, data = build(a.runs)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out/"REPORT.md").write_text(text)
    fr.dump(a.out/"results.json", data)
    print("Wrote", a.out/"REPORT.md", "ranked:", data["ranked"], "partial:", data["unranked_partial"])


if __name__ == "__main__": main()
