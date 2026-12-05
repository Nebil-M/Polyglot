"""Curated report for Polyglot-Hard v2 multi-system runs in benchmark/hard_runs."""
import argparse
import json
import math
import os
import re
from collections import defaultdict
from pathlib import Path

from benchmark import full_run as fr
from benchmark.hard_run import RUNS, VARIANTS, domain_specs, evaluate_submissions
from benchmark.run import dataset as v1_dataset

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT/"hard_results"


NAME_FIELDS = ("company", "caller", "patient", "customer", "owner", "project")


def name_key(v):
    return None if v is None else re.sub(r"[\W_]+", "", str(v).casefold())


def all_pass_normalized(row, accept=None):
    """Strict all-pass; free-text name fields compare after casefold + whitespace/punctuation stripping,
    plus the case's explicit homophone `accept` aliases. Everything else is unchanged (protocol, unexpected fields)."""
    if row.get("status") != "ok" or "submission_protocol" in (row.get("critical_failures") or []): return False
    if row.get("unexpected_fields"): return False
    pred, exp = row.get("prediction") or {}, row.get("expected") or {}
    for f, ok in (row.get("checks") or {}).items():
        if ok == "correct": continue
        if f not in NAME_FIELDS or f not in pred: return False
        allowed = {name_key(exp.get(f))} | {name_key(a) for a in (accept or {}).get(f, [])}
        if name_key(pred[f]) not in allowed: return False
    return True


def lenient_pass(row, submissions, specs):
    """Last submission's target fields correct, ignoring turn and submission count."""
    if row["status"] != "ok" or not submissions: return False
    last = dict(submissions[-1], turn=2)
    case = {"id": row["case_id"], "expected": row["expected"], "targets": row["target_fields"]}
    return bool(evaluate_submissions([last], case, specs[row["domain"]])[1]["target_pass"])


def collect(runs_dirs):
    """All score.json rows; trial 1 = <system>/calls, trial N = <system>/trial-N/calls.
    Each row is tagged: system, trial, _runs (source dir), _excluded (dataset analysis), lenient."""
    if isinstance(runs_dirs, (str, Path)): runs_dirs = [runs_dirs]
    rows = []
    for runs in runs_dirs:
        excl = set(analysis_config(runs).get("headline_exclude_phenomena") or [])
        cases = dataset_dir(runs)/"cases.json"
        data = json.loads(cases.read_text()) if cases.exists() else {}
        specs = {**v1_dataset()["domains"], **(data.get("domains") or {})}
        accept = {c["id"]: c.get("accept") or {} for c in data.get("cases", [])}
        found = [(1, p) for p in runs.glob("*/calls/*/*/score.json")]
        for p in runs.glob("*/trial-*/calls/*/*/score.json"):
            found.append((int(p.relative_to(runs).parts[1][len("trial-"):]), p))
        for trial, score in sorted(found, key=lambda x: str(x[1])):
            row = json.loads(score.read_text())
            sub = score.with_name("submissions.json")
            subs = json.loads(sub.read_text()) if sub.exists() else []
            rows.append({**row, "system": score.relative_to(runs).parts[0], "trial": trial,
                         "_runs": str(runs), "_excluded": bool(excl & set(row.get("phenomena") or [])),
                         "_excl_tags": sorted(excl & set(row.get("phenomena") or [])),
                         "lenient": lenient_pass(row, subs, specs)})
            rows[-1]["all_pass_raw"] = row.get("all_pass")
            rows[-1]["all_pass"] = all_pass_normalized(row, accept.get(row["case_id"]))
    return rows


def triplets(rows):
    """case -> variant -> row, keeping only cases with all variants ok."""
    by = defaultdict(dict)
    for r in rows:
        if r["status"] == "ok":
            by[(r["system"], r["case_id"])][r["variant"]] = r
    return {k: v for k, v in by.items() if set(v) == set(VARIANTS)}


def mcnemar_p(b, c):
    """Exact two-sided McNemar binomial p-value (descriptive, not confirmatory)."""
    n = b+c
    if n == 0: return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c)+1)) / 2**n
    return min(1.0, 2*tail)


def metrics(rows):
    n = len(rows)
    return {"n": n,
            "target_pass": sum(r["target_pass"] for r in rows)/n if n else None,
            "action_correct": sum(r["action_correct"] for r in rows)/n if n else None,
            "all_pass": sum(r["all_pass"] for r in rows)/n if n else None,
            "raw_score": sum(r["raw_score"] for r in rows)/n if n else None}


def discordance(trips, reference, variant):
    a_pass = sum(t[reference]["target_pass"] and not t[variant]["target_pass"] for t in trips.values())
    b_pass = sum(t[variant]["target_pass"] and not t[reference]["target_pass"] for t in trips.values())
    return {"reference": reference, "other": variant, "n": len(trips),
            "ref_pass_other_fail": a_pass, "other_pass_ref_fail": b_pass,
            "mcnemar_p": mcnemar_p(a_pass, b_pass)}


def curated(row):
    return {"system": row["system"], "trial": row["trial"], "case_id": row["case_id"], "variant": row["variant"],
            "domain": row["domain"], "language_pair": row["language_pair"],
            "dialect": row.get("dialect"),
            "phenomena": row["phenomena"], "status": row["status"],
            "expected": row.get("expected"), "prediction": row.get("prediction"),
            "checks": row.get("checks"), "target_fields": row.get("target_fields"),
            "target_pass": row.get("target_pass"), "action_correct": row.get("action_correct"),
            "all_pass": row.get("all_pass"),
            "switch_transcript": (row.get("user_transcripts") or {}).get("1"),
            "agent_text": row.get("agent_text"),
            "technical_attempts": row.get("technical_attempts", [])}


def table(headers, lines):
    out = ["| "+" | ".join(headers)+" |", "|"+"|".join("---" for _ in headers)+"|"]
    out += ["| "+" | ".join(str(x) for x in line)+" |" for line in lines]
    return out


def pct(x):
    return "-" if x is None else f"{x:.3f}"


def is_text(system):
    return system.startswith("text-control-")


def dataset_dir(runs):
    """benchmark/hard_v3_runs or benchmark/runs_slim/hard_v3 -> benchmark/hard_v3."""
    name = runs.name[:-len("_runs")] if runs.name.endswith("_runs") else runs.name
    base = runs.parent.parent if runs.parent.name == "runs_slim" else runs.parent
    return base/name


def analysis_config(runs):
    p = dataset_dir(runs)/"analysis.json"
    return json.loads(p.read_text()) if p.exists() else {}


def headline_table(systems, trips):
    head = [["system", "kind", "variant", "n", "target_pass (strict)", "lenient", "protocol_only_fail",
             "action_correct", "all_pass", "raw_score"]]
    for s in systems:
        for v in VARIANTS:
            rs = [t[v] for k, t in trips.items() if k[0] == s]
            m = metrics(rs)
            lenient = sum(bool(r.get("lenient")) for r in rs)/len(rs) if rs else None
            proto = sum(bool(r.get("lenient")) and not r["target_pass"] for r in rs)
            head.append([s, "text" if is_text(s) else "voice", v, m["n"], pct(m["target_pass"]),
                         pct(lenient), proto, pct(m["action_correct"]), pct(m["all_pass"]), pct(m["raw_score"])])
    return table(head[0], head[1:])


def build(rows, dataset_name="polyglot-hard", reasons=None):
    systems = sorted({r["system"] for r in rows})
    trips = triplets(r for r in rows if r["trial"] == 1)
    head_trips = {k: t for k, t in trips.items()
                  if not next(iter(t.values())).get("_excluded")}
    excl_phen = sorted({p for r in rows for p in r.get("_excl_tags", [])})
    lines = []
    lines.append(f"# {dataset_name} system comparison")
    lines.append("")
    if any(is_text(s) for s in systems):
        lines.append("> `text-control-*` rows are a non-voice diagnostic: gold caller texts "
                     "as text input (attribution control), not audio.")
        lines.append("")
    lines.append("## Coverage")
    lines.append("")
    cov = [["system", "kind", "trial", "ok", "technical_failure", "calls"]]
    cov += [[s, "text" if is_text(s) else "voice", t,
             sum(r["status"] == "ok" for r in rows if r["system"] == s and r["trial"] == t),
             sum(r["status"] == "technical_failure" for r in rows if r["system"] == s and r["trial"] == t),
             sum(r["system"] == s and r["trial"] == t for r in rows)]
            for s in systems for t in sorted({r["trial"] for r in rows if r["system"] == s})]
    lines += table(cov[0],cov[1:])
    lines.append("")
    lines.append("## Headline metrics (trial 1, complete english/mixed/intra/native quadruples only)")
    lines.append("")
    lines.append("> `target_pass (strict)` = target fields exact AND exactly one submission on the final turn (headline). "
                 "`lenient` = the last submission's target fields are correct regardless of turn or submission count. "
                 "`protocol_only_fail` = lenient pass but strict fail.")
    lines.append("")
    if excl_phen:
        excl_ids = sorted({k[1] for k in trips} - {k[1] for k in head_trips})
        lines.append(f"> Headline analysis excludes only the {len(excl_ids)} cases tagged "
                     f"`{'`, `'.join(excl_phen)}`: {', '.join(excl_ids)} (design decision, applied symmetrically "
                     "to all systems and variants; every other case, including all other `exact_value` cases, is "
                     "included). " + (reasons or "") +
                     " Raw results including them are in a section below.")
        lines.append("")
    lines += headline_table(systems, head_trips)
    lines.append("")
    lines.append("## Paired discordance (exact two-sided McNemar binomial, descriptive)")
    lines.append("")
    dis = [["system", "contrast", "n", "ref_pass_other_fail", "other_pass_ref_fail", "p"]]
    contrasts = [("english", "mixed"), ("english", "intra"), ("english", "native"),
                 ("native", "mixed")]
    for s in systems:
        ts = {k: t for k, t in head_trips.items() if k[0] == s}
        for a, b in contrasts:
            d = discordance(ts, a, b)
            dis.append([s, f"{a}→{b}", d["n"], d["ref_pass_other_fail"],
                        d["other_pass_ref_fail"], f"{d['mcnemar_p']:.4f}"])
    lines += table(dis[0],dis[1:])
    for dim, key in (("domain", "domain"), ("language pair", "language_pair"),
                     ("dialect", "dialect"), ("phenomenon", "phenomena")):
        lines.append("")
        lines.append(f"## By {dim} (complete quadruples)")
        lines.append("")
        rows_out = [["value", "system", "kind", "variant", "n", "target_pass", "action_correct"]]
        flat = [r for t in head_trips.values() for r in t.values()]
        for s in systems:
            values = sorted({x for r in flat if r["system"] == s
                             for x in (r.get(key) if isinstance(r.get(key), list) else [r.get(key)])})
            for val in values:
                for v in VARIANTS:
                    rs = [r for r in flat if r["system"] == s and r["variant"] == v
                          and (val in r.get(key, []) if isinstance(r.get(key), list) else r.get(key) == val)]
                    if rs:
                        m = metrics(rs)
                        rows_out.append([val, s, "text" if is_text(s) else "voice", v, m["n"],
                                         pct(m["target_pass"]), pct(m["action_correct"])])
        lines += table(rows_out[0],rows_out[1:])
    if excl_phen:
        lines.append("")
        lines.append(f"## Including {'/'.join(excl_phen)} cases (raw, confounded — see exclusion note above)")
        lines.append("")
        lines += headline_table(systems, trips)
    lines.append("")
    lines.append("## Reliability over k trials")
    lines.append("")
    lines.append("> pass@k = fraction of cases passing `target_pass` in ALL k trials for that variant; "
                 "only trials complete for every trial-1 case are used (partial trials are ignored; see Coverage), "
                 "and only cases with a complete ok quadruple in every used trial count. "
                 "Analysis-excluded cases are not counted.")
    lines.append("")
    rel = [["system", "kind", "variant", "k", "cases", "mean_target_pass", "pass@k"]]
    for s in systems:
        trial_ids = sorted({r["trial"] for r in rows if r["system"] == s})
        per_trial = [triplets(r for r in rows if r["system"] == s and r["trial"] == t)
                     for t in trial_ids]
        full = len(per_trial[0])
        keep = [i for i, t in enumerate(per_trial) if len(t) == full]
        trial_ids, per_trial = [trial_ids[i] for i in keep], [per_trial[i] for i in keep]
        eligible = [cid for cid in {k[1] for k in per_trial[0]}
                    if all((s, cid) in t and not t[(s, cid)]["english"].get("_excluded")
                           for t in per_trial)]
        k = len(trial_ids)
        for v in VARIANTS:
            cells = [[per_trial[i][(s, cid)][v]["target_pass"] for i in range(k)]
                     for cid in eligible]
            rel.append([s, "text" if is_text(s) else "voice", v, k, len(cells),
                        pct(sum(sum(c) for c in cells)/(len(cells)*k) if cells else None),
                        pct(sum(all(c) for c in cells)/len(cells) if cells else None)])
    lines += table(rel[0], rel[1:])
    if any(is_text(s) for s in systems):
        lines.append("")
        lines.append("## Attribution: target_pass per case × variant (voice systems vs text control)")
        lines.append("")
        text_systems = [s for s in systems if is_text(s)]
        voice_systems = [s for s in systems if not is_text(s)]
        grid = [["case", "variant"]+[s if not is_text(s) else s+" (text)" for s in systems]]
        lookup = {(r["system"], r["case_id"], r["variant"]): r for r in rows if r["trial"] == 1}
        keys = sorted({(r["case_id"], r["variant"]) for r in rows if r["trial"] == 1})
        for case_id, variant in keys:
            cells = []
            for s in systems:
                r = lookup.get((s, case_id, variant))
                cells.append("1" if r and r.get("target_pass") else
                             "0" if r and r["status"] == "ok" else "·")
            grid.append([case_id, variant]+cells)
        lines += table(grid[0], grid[1:])
    lines.append("")
    lines.append("## Target failures (trial 1, all ok calls)")
    lines.append("")
    fail = [["system", "case", "variant", "target", "expected", "got", "switch transcript"]]
    for r in sorted((r for r in rows if r["trial"] == 1),
                    key=lambda r: (r["system"], r["case_id"], r["variant"])):
        if r["status"] != "ok": continue
        for f in r.get("target_fields") or []:
            if (r.get("checks") or {}).get(f) != "correct":
                got = (r.get("prediction") or {}).get(f, "<missing>")
                fail.append([r["system"], r["case_id"], r["variant"], f,
                             (r.get("expected") or {}).get(f), got,
                             (r.get("user_transcripts") or {}).get("1") or ""])
    lines += table(fail[0],fail[1:])
    lines.append("")
    return "\n".join(lines)


def export_agent_audio(rows, out):
    """Shareable WAV copy of every scored call's agent audio plus an index."""
    index = []
    for r in rows:
        runs = Path(r["_runs"])
        calls = runs/r["system"]/("calls" if r["trial"] == 1 else f"trial-{r['trial']}/calls")
        src = calls/r["case_id"]/r["variant"]/"agent.wav"
        if not src.exists(): continue
        base = out/"agent_audio"/r["system"]
        if r["trial"] > 1: base = base/f"trial-{r['trial']}"
        dest = base/r["case_id"]/(r["variant"]+".wav")
        dest.parent.mkdir(parents=True, exist_ok=True)
        blob = src.read_bytes()
        if not dest.exists() or dest.read_bytes() != blob:
            dest.write_bytes(blob)
        index.append({"system": r["system"], "trial": r["trial"],
            "case_id": r["case_id"], "variant": r["variant"],
            "path": os.path.relpath(dest.resolve(), ROOT),
            "caller_audio": f"{dataset_dir(runs).name}/audio/{r['case_id']}/{r['variant']}/",
            "target_pass": r.get("target_pass"), "all_pass": r.get("all_pass")})
    if not index: return 0
    fr.dump(out/"agent_audio"/"index.json", sorted(index,
        key=lambda x: (x["system"], x["trial"], x["case_id"], x["variant"])))
    return len(index)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runs", type=Path, nargs="+", default=[RUNS])
    p.add_argument("--out", type=Path, default=RESULTS)
    args = p.parse_args()
    rows = collect(args.runs)
    args.out.mkdir(parents=True, exist_ok=True)
    fr.dump(args.out/"results.json", [curated(r) for r in rows])
    n = export_agent_audio(rows, args.out)
    names, reasons = [], []
    for runs in args.runs:
        cases = dataset_dir(runs)/"cases.json"
        if cases.exists():
            names.append(json.loads(cases.read_text()).get("version", "polyglot-hard"))
        cfg = analysis_config(runs)
        if cfg.get("reason"): reasons.append(cfg["reason"])
    report = build(rows, " + ".join(names) or "polyglot-hard", " ".join(reasons))
    (args.out/"REPORT.md").write_text(report)
    print("Wrote", args.out/"REPORT.md", f"({len(rows)} calls, {n} agent clips)", flush=True)
    return 0


if __name__ == "__main__": raise SystemExit(main())
