"""Parity check: vendored grader (grader/grade.py) vs repo scorer
(benchmark/hard_run.evaluate_submissions) on synthetic submissions.

Run from repo root: ../.polyglot-venv/bin/python -m valkyrie.check_parity
"""
import importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from benchmark import hard_run as hr
from benchmark.run import dataset as v1_dataset

_spec = importlib.util.spec_from_file_location("vendored_grade", Path(__file__).parent/"grader"/"grade.py")
grade = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(grade)

KEYS = ["checks", "unexpected_fields", "raw_score", "all_pass", "critical_failures",
        "target_score", "target_pass", "action_correct"]


def scenarios(case):
    """(record, turn) pairs covering normalize paths and protocol violations."""
    e = case["expected"]
    def sub(rec, turn=2):
        return [{"turn": turn, "tool_name": "submit_polyglot_handoff",
                 "parameters": {"record_json": json.dumps(rec, ensure_ascii=False)}}]
    noisy = {}
    for f, v in e.items():
        if isinstance(v, str): noisy[f] = f" {v} "
        elif isinstance(v, int): noisy[f] = v
        else: noisy[f] = v
    wrong = {f: ("ZZZ" if isinstance(v, str) else 999 if v is not None else "x") for f, v in e.items()}
    missing = {f: v for f, v in list(e.items())[:-2]}
    extra = dict(e, bogus_field="x")
    denorm = dict(e)
    if "contact_phone" in e: denorm["contact_phone"] = " ".join(str(e["contact_phone"]))
    if "account_id" in e and isinstance(e["account_id"], str):
        denorm["account_id"] = e["account_id"].lower().replace("", "-")[1:-1]
    if "close_date" in e: denorm["close_date"] = f"on {e['close_date']} please"
    early = sub(e, 1)
    two = sub(e)+sub(e, 2)
    return [sub(e), sub(noisy), sub(denorm), sub(wrong), sub(missing), sub(extra),
            sub({}), early, two, []]


def check(data_path):
    data = json.loads(data_path.read_text())
    domains = hr.domain_specs(data, v1_dataset()["domains"], data["cases"])
    bad = 0
    for case in data["cases"]:
        spec = domains[case["domain"]]
        gold = {"case_id": case["id"], "variant": "english", "domain": case["domain"],
                "language_pair": case["language_pair"], "spec": spec,
                "expected": case["expected"], "targets": case["targets"]}
        for calls in scenarios(case):
            pred_a, r_a = hr.evaluate_submissions(calls, case, spec)
            pred_b, r_b = grade.evaluate(calls, gold)
            for k in KEYS:
                if r_a.get(k) != r_b.get(k):
                    bad += 1
                    print("MISMATCH", case["id"], k, "repo:", r_a.get(k), "vendored:", r_b.get(k))
            if pred_a != pred_b:
                bad += 1
                print("MISMATCH", case["id"], "pred", pred_a, pred_b)
    return bad


def main():
    bad = sum(check(hr.HARD.parent/d/"cases.json") for d in ("hard", "hard_v3", "hard_v3b"))
    print("parity:", "FAIL" if bad else "0 mismatches")
    return bool(bad)


if __name__ == "__main__":
    raise SystemExit(main())
