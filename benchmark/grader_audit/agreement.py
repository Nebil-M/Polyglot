"""Score human labels against the deterministic grader (and the LLM judge).

Input: a labeled CSV with at least item_id and human_pass (1/0; blank =
unlabeled), e.g. the export from sheet.html or a filled-in sheet.csv. Items are
resolved through the frozen sample.json to their calls; the deterministic
target_pass is read from the runs (it is never stored in the sheet).

    ../.polyglot-venv/bin/python -m benchmark.grader_audit.agreement labels.csv [--out report.md]
"""
import argparse
import csv
import json
from pathlib import Path

from benchmark.grader_audit.common import (HERE, case_of, cohen_kappa, confusion, failure_mode, kappa_ci,
                                           load_rows, rows_by_key, scored)


def load_labels(path):
    out = {}
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            v = (r.get("human_pass") or "").strip()
            if v in ("0", "1"):
                out[r["item_id"].strip()] = {"human_pass": int(v), "notes": r.get("notes", "")}
    return out


def evaluate(path):
    sample = json.loads((HERE/"sample.json").read_text())
    rows = rows_by_key(scored(load_rows()))
    judge = {}
    jp = HERE/"llm_judge"/"results.csv"
    if jp.exists():
        judge = {r["key"]: int(r["judge_full_pass"]) for r in csv.DictReader(open(jp))}
    labels = load_labels(path)
    items = []
    for it in sample["items"]:
        if it["item_id"] not in labels: continue
        row = rows.get(it["key"])
        if row is None: continue
        items.append({"item_id": it["item_id"], "key": it["key"], "human": labels[it["item_id"]]["human_pass"],
                      "grader": int(bool(row["target_pass"])), "judge": judge.get(it["key"]),
                      "notes": labels[it["item_id"]]["notes"], "failure_mode": failure_mode(row),
                      "expected": {f: case_of(row)["expected"].get(f) for f in case_of(row)["targets"]},
                      "pred": {f: (row.get("prediction") or {}).get(f, "<missing>") for f in case_of(row)["targets"]}})
    return sample, items


def report_lines(path, heading_level=2):
    sample, items = evaluate(path)
    h = "#"*heading_level
    L = [f"{h} Human labels: `{Path(path).name}`", ""]
    if not items:
        return L + ["No labeled items (human_pass must be 1 or 0).", ""]
    g = [x["grader"] for x in items]; hu = [x["human"] for x in items]
    k = cohen_kappa(g, hu); lo, hi = kappa_ci(g, hu); c = confusion(g, hu)
    agree = sum(a == b for a, b in zip(g, hu))/len(items)
    L += [f"- Labeled items: {len(items)}/{len(sample['items'])}",
          f"- **Agreement with deterministic target_pass: {100*agree:.1f}%; Cohen's κ = {k:.3f} "
          f"[95% bootstrap {lo:.3f}, {hi:.3f}]**",
          f"- both pass {c['both_pass']}, both fail {c['both_fail']}, grader pass / human fail "
          f"{c['grader_pass_other_fail']}, grader fail / human pass {c['grader_fail_other_pass']}"]
    jj = [x for x in items if x["judge"] is not None]
    if jj:
        kj = cohen_kappa([x["human"] for x in jj], [x["judge"] for x in jj])
        aj = sum(x["human"] == x["judge"] for x in jj)/len(jj)
        L.append(f"- (secondary) human vs LLM judge_full_pass on the same items: {100*aj:.1f}%, κ = {kj:.3f}")
    L.append("")
    dis = [x for x in items if x["grader"] != x["human"]]
    L += [f"Disagreements ({len(dis)}):", ""]
    if dis:
        L += ["| item | call | grader | human | grader failure mode | gold | submitted | human notes |",
              "|---|---|---|---|---|---|---|---|"]
        for x in dis:
            L.append("| " + " | ".join(str(v).replace("|", "\\|").replace("\n", " ") for v in [
                x["item_id"], x["key"], x["grader"], x["human"], x["failure_mode"],
                json.dumps(x["expected"], ensure_ascii=False), json.dumps(x["pred"], ensure_ascii=False),
                x["notes"]]) + " |")
    L.append("")
    return L


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("labels", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    lines = report_lines(args.labels)
    text = "\n".join(lines)+"\n"
    print(text)
    if args.out: args.out.write_text(text)
    return 0


if __name__ == "__main__": raise SystemExit(main())
