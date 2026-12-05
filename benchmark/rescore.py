"""Rescore stored hard calls from submissions.json with the current grader (no API calls).

Rewrites the scoring fields of every ok score.json under benchmark/<dataset>_runs (not superseded).
    python -m benchmark.rescore
"""
import json
from pathlib import Path

from benchmark import full_run as fr
from benchmark.hard_run import domain_specs, evaluate_submissions
from benchmark.run import dataset as v1_dataset

ROOT = Path(__file__).resolve().parent
DATASETS = {"hard": "hard_runs", "hard_v3": "hard_v3_runs", "hard_v3b": "hard_v3b_runs", "hard_v4": "hard_v4_runs"}
FIELDS = ("checks", "unexpected_fields", "raw_score", "gated_score", "all_pass", "critical_failures",
          "target_fields", "target_score", "target_pass", "action_correct")


def main():
    changed = total = 0
    for ds, runs in DATASETS.items():
        data = json.loads((ROOT/ds/"cases.json").read_text())
        specs = domain_specs(data, v1_dataset()["domains"], data["cases"])
        cases = {c["id"]: c for c in data["cases"]}
        for path in sorted((ROOT/runs).rglob("score.json")):
            if "superseded" in path.parts: continue
            row = json.loads(path.read_text())
            sub = path.with_name("submissions.json")
            if row.get("status") != "ok" or not sub.exists(): continue
            case = cases[row["case_id"]]
            pred, result = evaluate_submissions(json.loads(sub.read_text()), case, specs[case["domain"]])
            new = {k: result[k] for k in FIELDS if k in result}
            total += 1
            if any(row.get(k) != v for k, v in new.items()) or row.get("prediction") != pred:
                changed += 1
                if row.get("target_pass") != new["target_pass"] or row.get("all_pass") != new["all_pass"]:
                    print("FLIP", ds, path.relative_to(ROOT/runs).parent, "target", row.get("target_pass"), "->",
                          new["target_pass"], "all_pass", row.get("all_pass"), "->", new["all_pass"])
                row.update(new, prediction=pred)
                fr.dump(path, row)
    print("rescored", total, "calls;", changed, "changed")


if __name__ == "__main__": main()
