"""Curated report for Polyglot-Hard v2 multi-system runs in benchmark/hard_runs."""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

from benchmark import full_run as fr
from benchmark.hard_run import RUNS, VARIANTS

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT/"hard_results"


def collect(runs=RUNS):
    rows = []
    for score in sorted(runs.glob("*/calls/*/*/score.json")):
        system = score.relative_to(runs).parts[0]
        rows.append({**json.loads(score.read_text()), "system": system})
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
    return {"system": row["system"], "case_id": row["case_id"], "variant": row["variant"],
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
    """benchmark/hard_v3_runs -> benchmark/hard_v3 (dataset dir beside the runs dir)."""
    name = runs.name[:-len("_runs")] if runs.name.endswith("_runs") else runs.name
    return runs.with_name(name)


def analysis_config(runs):
    p = dataset_dir(runs)/"analysis.json"
    return json.loads(p.read_text()) if p.exists() else {}


def headline_table(systems, trips):
    head = [["system", "kind", "variant", "n", "target_pass", "action_correct", "all_pass", "raw_score"]]
    for s in systems:
        for v in VARIANTS:
            rs = [t[v] for k, t in trips.items() if k[0] == s]
            m = metrics(rs)
            head.append([s, "text" if is_text(s) else "voice", v, m["n"], pct(m["target_pass"]),
                         pct(m["action_correct"]), pct(m["all_pass"]), pct(m["raw_score"])])
    return table(head[0], head[1:])


def build(rows, cfg=None, dataset_name="polyglot-hard"):
    cfg = cfg or {}
    exclude = set(cfg.get("headline_exclude_phenomena") or [])
    systems = sorted({r["system"] for r in rows})
    trips = triplets(rows)
    head_trips = {k: t for k, t in trips.items()
                  if not exclude & set(next(iter(t.values())).get("phenomena") or [])}
    lines = []
    lines.append(f"# {dataset_name} system comparison")
    lines.append("")
    if any(is_text(s) for s in systems):
        lines.append("> `text-control-*` rows are a non-voice diagnostic: gold caller texts "
                     "as text input (attribution control), not audio.")
        lines.append("")
    lines.append("## Coverage")
    lines.append("")
    cov = [["system", "kind", "ok", "technical_failure", "calls"]]
    cov += [[s, "text" if is_text(s) else "voice",
             sum(r["status"] == "ok" for r in rows if r["system"] == s),
             sum(r["status"] == "technical_failure" for r in rows if r["system"] == s),
             sum(r["system"] == s for r in rows)] for s in systems]
    lines += table(cov[0],cov[1:])
    lines.append("")
    lines.append("## Headline metrics (complete english/mixed/intra/native quadruples only)")
    lines.append("")
    if exclude:
        n_excl = len({k[1] for k in trips} - {k[1] for k in head_trips})
        lines.append(f"> Headline analysis excludes cases tagged `{'`, `'.join(sorted(exclude))}` "
                     f"({n_excl} case(s); design decision, applied symmetrically "
                     "to all systems and variants). " + cfg.get("reason", "") +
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
    if exclude:
        lines.append("")
        lines.append(f"## Including {'/'.join(sorted(exclude))} cases (raw, confounded — see exclusion note above)")
        lines.append("")
        lines += headline_table(systems, trips)
    if any(is_text(s) for s in systems):
        lines.append("")
        lines.append("## Attribution: target_pass per case × variant (voice systems vs text control)")
        lines.append("")
        text_systems = [s for s in systems if is_text(s)]
        voice_systems = [s for s in systems if not is_text(s)]
        grid = [["case", "variant"]+[s if not is_text(s) else s+" (text)" for s in systems]]
        lookup = {(r["system"], r["case_id"], r["variant"]): r for r in rows}
        keys = sorted({(r["case_id"], r["variant"]) for r in rows})
        for case_id, variant in keys:
            cells = []
            for s in systems:
                r = lookup.get((s, case_id, variant))
                cells.append("1" if r and r.get("target_pass") else
                             "0" if r and r["status"] == "ok" else "·")
            grid.append([case_id, variant]+cells)
        lines += table(grid[0], grid[1:])
    lines.append("")
    lines.append("## Target failures (all ok calls)")
    lines.append("")
    fail = [["system", "case", "variant", "target", "expected", "got", "switch transcript"]]
    for r in sorted(rows, key=lambda r: (r["system"], r["case_id"], r["variant"])):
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


def export_agent_audio(rows, runs, out):
    """Shareable WAV copy of every scored call's agent audio plus an index."""
    index = []
    for r in rows:
        src = runs/r["system"]/"calls"/r["case_id"]/r["variant"]/"agent.wav"
        if not src.exists(): continue
        dest = out/"agent_audio"/r["system"]/r["case_id"]/(r["variant"]+".wav")
        dest.parent.mkdir(parents=True, exist_ok=True)
        blob = src.read_bytes()
        if not dest.exists() or dest.read_bytes() != blob:
            dest.write_bytes(blob)
        index.append({"system": r["system"], "case_id": r["case_id"], "variant": r["variant"],
            "path": str(dest.resolve().relative_to(ROOT)),
            "caller_audio": f"{dataset_dir(runs).name}/audio/{r['case_id']}/{r['variant']}/",
            "target_pass": r.get("target_pass"), "all_pass": r.get("all_pass")})
    fr.dump(out/"agent_audio"/"index.json", sorted(index, key=lambda x: (x["system"], x["case_id"], x["variant"])))
    return len(index)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runs", type=Path, default=RUNS)
    p.add_argument("--out", type=Path, default=RESULTS)
    args = p.parse_args()
    rows = collect(args.runs)
    args.out.mkdir(parents=True, exist_ok=True)
    fr.dump(args.out/"results.json", [curated(r) for r in rows])
    n = export_agent_audio(rows, args.runs, args.out)
    cases = dataset_dir(args.runs)/"cases.json"
    if cases.exists():
        name = json.loads(cases.read_text()).get("version", "polyglot-hard")
    else:
        man = next(args.runs.glob("*/manifest.json"), None)
        name = json.loads(man.read_text()).get("dataset", "polyglot-hard") if man else "polyglot-hard"
    report = build(rows, analysis_config(args.runs), name)
    (args.out/"REPORT.md").write_text(report)
    print("Wrote", args.out/"REPORT.md", f"({len(rows)} calls, {n} agent clips)", flush=True)
    return 0


if __name__ == "__main__": raise SystemExit(main())
