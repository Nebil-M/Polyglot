"""Polyglot-Hard v2 verifier (stdlib only): deterministic exact-match scoring of the agent's
submit_polyglot_handoff tool call. Vendored from revenue/eval.py exact()/parse(),
benchmark/run.py score(), benchmark/targets.py target_metrics() and
benchmark/hard_run.py evaluate_submissions() (protocol: exactly one tool call, on turn 2)."""
import argparse, json, re
from pathlib import Path

TOOL = "submit_polyglot_handoff"


def exact(field, actual, expected):
    if expected is None: return actual is None
    if type(expected) is int: return type(actual) is int and actual == expected
    return isinstance(actual, str) and actual.strip().casefold() == expected.casefold()


def parse(text):
    text = text.strip()
    m = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S | re.I)
    if m: text = m.group(1)
    obj = json.loads(text)
    if not isinstance(obj, dict): raise ValueError("Expected a JSON object")
    return obj


def parse_submission(call):
    try: return parse(call["parameters"]["record_json"])
    except (KeyError, ValueError, TypeError, AttributeError): return {}


def normalize_value(rule, v):
    if v is None or rule is None: return v
    if rule in ("digits", "alnum"):
        s = v if isinstance(v, str) else str(v)
        return re.sub(r"[^0-9]", "", s) if rule == "digits" else re.sub(r"[^A-Za-z0-9]", "", s).upper()
    if rule == "date":
        m = re.search(r"(?:\d{4}-)?(\d{2}-\d{2})", str(v).strip())
        return m[1] if m else str(v).strip()
    return v


def score(actual, expected, spec):
    if not isinstance(actual, dict): actual = {}
    checks = {f: "missing" if f not in actual else "correct" if exact(f, actual[f], v) else "wrong"
              for f, v in expected.items()}
    unexpected = sorted(set(actual) - set(expected))
    raw = sum(v == "correct" for v in checks.values())/len(checks)
    critical = [k for k in spec["critical"] if checks[k] != "correct"]
    return dict(checks=checks, unexpected_fields=unexpected, raw_score=raw,
                gated_score=0.0 if critical else raw, all_pass=raw == 1 and not unexpected,
                critical_failures=critical)


def evaluate(calls, gold):
    spec, norm = gold["spec"], gold["spec"].get("normalize") or {}
    final = [c for c in calls if c.get("turn") == 2 and c.get("tool_name") == TOOL]
    early = [c for c in calls if c.get("turn") != 2]
    pred = parse_submission(final[0]) if len(final) == 1 else {}
    scored = {f: normalize_value(norm.get(f), v) for f, v in pred.items()}
    expected = {f: normalize_value(norm.get(f), v) for f, v in gold["expected"].items()}
    r = score(scored, expected, spec)
    if early or len(final) != 1 or len(calls) != 1:
        r["critical_failures"].append("submission_protocol"); r["all_pass"] = False; r["gated_score"] = 0
    t = gold["targets"]; ok = sum(r["checks"].get(f) == "correct" for f in t)
    r.update(target_fields=list(t), target_score=ok/len(t), target_pass=ok == len(t),
             action_correct=r["checks"].get("next_action") == "correct")
    if "submission_protocol" in r["critical_failures"]:
        r.update(target_score=0.0, target_pass=False, action_correct=False)
    return pred, r


def grade(gold, artifacts):
    path = artifacts/"submissions.json"
    error = None
    try: calls = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e: calls, error = [], f"no readable submissions.json: {type(e).__name__}"
    if not isinstance(calls, list): calls, error = [], "submissions.json is not a list"
    pred, r = evaluate(calls, gold)
    reward = float(r["target_pass"])
    rewards = {"reward": reward, "all_pass": float(r["all_pass"]), "action_correct": float(r["action_correct"]),
               "target_score": r["target_score"], f"variant/{gold['variant']}": reward,
               f"language/{gold['language_pair']}": reward, f"domain/{gold['domain']}": reward,
               f"domain/{gold['domain']}/variant/{gold['variant']}": reward}
    rewards.update({f"field/{f}": float(s == "correct") for f, s in r["checks"].items()})
    details = {"status": "error" if error else "success",
               "scores": {"target_pass": {"value": reward*100}, "all_pass": {"value": float(r["all_pass"])*100}},
               "metadata": {"case_id": gold["case_id"], "variant": gold["variant"], "error": error,
                            "n_tool_calls": len(calls), "prediction": pred, "expected": gold["expected"], **r}}
    return rewards, details


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--expected", type=Path, default=Path("/tests/expected.json"))
    p.add_argument("--artifacts", type=Path, default=Path("/logs/artifacts"))
    p.add_argument("--out-dir", type=Path, default=Path("/logs/verifier"))
    a = p.parse_args()
    rewards, details = grade(json.loads(a.expected.read_text(encoding="utf-8")), a.artifacts)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    (a.out_dir/"reward.json").write_text(json.dumps(rewards)+"\n")
    (a.out_dir/"details.json").write_text(json.dumps(details, ensure_ascii=False, indent=1)+"\n", encoding="utf-8")
    print(json.dumps(rewards))


if __name__ == "__main__":
    main()
