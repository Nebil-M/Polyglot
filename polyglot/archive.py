"""Re-grade teammates' saved calls with this harness's graders, with no API calls.

`archive/revenue-voice-eval/runs` holds the calls behind Abdullah's leaderboard (form and CRM modes).
`archive/live-batch` holds Alex's interruption-mode calls; `polyglot interrupt-score` re-grades those.
"""

import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from polyglot.record import load_records
from polyglot.scoring import score

VARIANTS = {"english": "control", "mixed": "code_switched", "intra": "intra", "native": "native"}


def saved_calls(runs: Path):
    """Yield (system, situation mode, task, variant, tool calls) for trial 1 of every saved call."""
    for path in sorted(runs.glob("hard*/*/calls/*/*/score.json")):
        calls = path.with_name("submissions.json")
        submissions = []
        for call in json.loads(calls.read_text()) if calls.exists() else []:
            try:
                fields = json.loads(call["parameters"]["record_json"])
            except (KeyError, TypeError, ValueError):
                fields = None
            submissions.append({"turn": call["turn"], "name": call.get("tool_name"), "fields": fields})
        yield path.parts[-5], "form", path.parts[-3], VARIANTS[path.parts[-2]], submissions
    for path in sorted(runs.glob("revenue_state/*/*/*/result.json")):
        trace = json.loads(path.read_text())["trace"]
        calls = [{"turn": c["turn"], "name": c["tool_name"], "fields": c["arguments"]} for c in trace]
        yield path.parts[-4], "crm", path.parts[-3], VARIANTS[path.parts[-2]], calls


def leaderboard(runs: Path, situations: Path) -> List[dict]:
    records = {(r.mode, r.task, r.variant): r for r in load_records(situations)}
    tasks: Dict[str, Dict[tuple, List[bool]]] = defaultdict(lambda: defaultdict(list))
    for system, mode, task, variant, calls in saved_calls(runs):
        record = records[(mode, task, variant)]
        if record.headline:
            tasks[system][(mode, task)].append(score(record, calls).all_pass)
    rows = []
    for system, by_task in tasks.items():
        calls = [passed for task in by_task.values() for passed in task]
        rows.append({
            "system": system,
            "polyglot_score": round(sum(all(task) for task in by_task.values()) / len(by_task), 3),
            "tasks": len(by_task),
            "per_call_pass": round(sum(calls) / len(calls), 3),
            "calls": len(calls),
        })
    return sorted(rows, key=lambda row: -row["polyglot_score"])
