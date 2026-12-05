# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Polyglot dataset metric: mean judge accuracy overall, per variant, per field, and the code-switching gap."""

import argparse
import json
from collections import defaultdict


def rewards_of(line):
    if isinstance(line, dict) and "task_id" in line:
        result = line.get("result") or {}
        return (result.get("verifier_result") or {}).get("rewards") or result.get("rewards")
    return line


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-i", required=True)
    parser.add_argument("-o", required=True)
    args = parser.parse_args()
    lines = [json.loads(line) for line in open(args.i) if line.strip()]
    values = defaultdict(list)
    for line in lines:
        rewards = rewards_of(line) or {}
        values["reward"].append(float(rewards.get("reward", 0.0)))
        for key, value in rewards.items():
            if key != "reward":
                values[key].append(float(value))
    mean = {key: sum(v) / len(v) * 100 for key, v in values.items() if v}
    output = {"score": mean.get("reward", 0.0)}
    output.update({key.replace("/", "_"): value for key, value in sorted(mean.items()) if key != "reward"})
    if "variant/code_switched" in mean and "variant/english_only" in mean:
        output["code_switch_gap"] = mean["variant/english_only"] - mean["variant/code_switched"]
    output["n_tasks"] = len(lines)
    json.dump(output, open(args.o, "w"))


if __name__ == "__main__":
    main()
