# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Polyglot dataset metric: mean accuracy overall and per variant, situation, task type and field, plus the
code-switching gap (control minus code-switched) overall and per situation."""

import argparse
import json
from collections import defaultdict


VARIANTS = ("code_switched", "control", "intra", "native")


def task_name(line):
    return str(line.get("task_id", "") if isinstance(line, dict) else "").rsplit("/", 1)[-1]


def pair_of(line):
    """The task a call belongs to: its ID without the variant suffix."""
    task = task_name(line)
    for variant in VARIANTS:
        if task.endswith("-" + variant):
            return task[: -len(variant) - 1]
    return None


def rewards_of(line):
    if isinstance(line, dict) and "task_id" in line:
        result = line.get("result") or {}
        return (result.get("verifier_result") or {}).get("rewards") or result.get("rewards")
    return line


def failed_rewards(line):
    """Zero rewards for a task with no verifier result, with group keys read from its ID (`<situation>-<task>-<variant>`)."""
    task = task_name(line)
    rewards = {"reward": 0.0, "all_pass": 0.0, "target_pass": 0.0}
    for variant in VARIANTS:
        if task.endswith("-" + variant):
            situation = task.split("-", 1)[0]
            rewards.update({f"variant/{variant}": 0.0, f"situation/{situation}": 0.0, f"situation/{situation}/variant/{variant}": 0.0})
    return rewards


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-i", required=True)
    parser.add_argument("-o", required=True)
    args = parser.parse_args()
    lines = [json.loads(line) for line in open(args.i) if line.strip()]
    values = defaultdict(list)
    pairs = defaultdict(list)
    for line in lines:
        rewards = rewards_of(line) or failed_rewards(line)
        if pair_of(line):
            pairs[pair_of(line)].append(float(rewards.get("all_pass", 0.0)) == 1.0)
        values["reward"].append(float(rewards.get("reward", 0.0)))
        for key, value in rewards.items():
            if key != "reward":
                values[key].append(float(value))
    mean = {key: sum(v) / len(v) * 100 for key, v in values.items() if v}
    output = {"score": mean.get("reward", 0.0)}
    output.update({key.replace("/", "_"): value for key, value in sorted(mean.items()) if key != "reward"})
    for key in [k for k in mean if k.endswith("variant/code_switched")]:
        control = key[: -len("code_switched")] + "control"
        if control in mean:
            prefix = key[: -len("variant/code_switched")].replace("/", "_")
            output[f"{prefix}code_switch_gap"] = mean[control] - mean[key]
    if pairs:
        # Polyglot score: the share of tasks whose form is fully right in every language variant.
        output["polyglot_score"] = sum(all(passed) for passed in pairs.values()) / len(pairs) * 100
    output["n_tasks"] = len(lines)
    json.dump(output, open(args.o, "w"))


if __name__ == "__main__":
    main()
