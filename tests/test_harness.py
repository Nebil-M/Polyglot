import asyncio
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from polyglot.audio import silence, write_wav
from polyglot.models import get_model
from polyglot.models.base import handoff_tool, instructions_for
from polyglot.record import load_records
from polyglot.scoring import score

ROOT = Path(__file__).resolve().parents[1]
SITUATIONS = ROOT / "situations"


def copy_situations(tmp_path: Path) -> Path:
    """A copy of `situations/` with silent audio, so tests never need real recordings."""
    out = tmp_path / "situations"
    shutil.copytree(SITUATIONS, out, ignore=shutil.ignore_patterns("*.wav"))
    for record in load_records(out, ["hospital"]):
        for path in record.turn_audio:
            write_wav(Path(path), silence(0.2))
    return out


def anna():
    return load_records(SITUATIONS, tasks=["correction-01"])[0]


def submit(fields, turn=2):
    return [{"turn": turn, "fields": fields}]


def test_tasks_load_as_matched_pairs():
    records = load_records(SITUATIONS)
    pairs = {}
    for record in records:
        pairs.setdefault(record.pair_id, {})[record.variant] = record
        assert (record.turns[-1] == "That's all. Please submit the handoff now.") == (record.variant != "native")
        assert len(record.turn_audio) == len(record.turns)
        assert all(Path(p).exists() for p in record.turn_audio), record.id
    assert {r.situation for r in records} == {"crm", "deal_desk", "hospital", "revenue", "support", "workplace"}
    for pair in pairs.values():
        assert set(pair) in ({"code_switched", "control"}, {"code_switched", "control", "intra", "native"})
        if "native" in pair:
            assert len(pair["intra"].languages) == 2 and pair["native"].languages == pair["code_switched"].languages[1:]
        assert pair["code_switched"].expected == pair["control"].expected
        assert pair["control"].languages == ["en"] and len(pair["code_switched"].languages) == 2


def test_bad_tasks_are_rejected(tmp_path):
    situations = copy_situations(tmp_path)
    task = situations / "hospital/tasks/correction-01.yaml"
    good = yaml.safe_load(task.read_text())
    for change in ({"task_type": "nope"}, {"expected": {"department": "oncology"}}, {"expected": {"shoe_size": "9"}}):
        task.write_text(yaml.safe_dump({**good, **change}))
        with pytest.raises(ValueError):
            load_records(situations, ["hospital"])


def test_handoff_tool_has_one_parameter_per_field():
    record = load_records(SITUATIONS, ["revenue"])[0]
    tool = handoff_tool(record.fields)
    properties = tool["parameters"]["properties"]
    assert set(properties) == set(record.fields)
    assert properties["seats"]["type"] == "integer"
    assert properties["product"]["enum"] == ["basic", "premium"]
    assert tool["name"] in instructions_for(record.role, record.policy)


def test_correct_form_scores_one():
    record = anna()
    result = score(record, submit({**record.expected, "CALLER": "ignored"}))
    assert result.score == 1.0 and set(result.labels.values()) == {"correct"}
    assert score(record, submit({**record.expected, "caller": "  anna   KOWALSKA "})).score == 1.0


def test_critical_field_zeroes_the_score():
    record = anna()
    result = score(record, submit({**record.expected, "department": "cardiology"}))
    assert result.labels["department"] == "wrong" and result.critical_failures == ["department"]
    assert result.score == 0.0 and result.correct_fraction == pytest.approx(7 / 8)
    # `caller` is not critical, so missing it only lowers the score.
    result = score(record, submit({k: v for k, v in record.expected.items() if k != "caller"}))
    assert result.labels["caller"] == "missed" and result.score == pytest.approx(7 / 8)


def test_unknown_values_must_stay_empty():
    record = load_records(SITUATIONS, tasks=["missing-quantity-ar-en"])[0]
    assert record.expected["seats"] is None
    filled = {k: v for k, v in record.expected.items() if v is not None}
    assert score(record, submit(filled)).score == 1.0
    assert score(record, submit({**filled, "seats": 40})).labels["seats"] == "wrong"
    assert score(record, submit({**filled, "budget_usd": "40000"})).labels["budget_usd"] == "wrong"


def test_form_must_be_submitted_once_after_the_last_turn():
    record = anna()
    assert score(record, []).protocol_error == "no handoff submitted"
    assert score(record, []).score == 0.0 and set(score(record, []).labels.values()) == {"missed"}
    early = score(record, submit(record.expected, turn=1))
    assert early.protocol_error and early.score == 0.0 and early.correct_fraction == 1.0
    assert score(record, submit(record.expected) * 2).score == 0.0


def test_mock_run_writes_results(tmp_path):
    from polyglot.runner import run_sync

    situations = copy_situations(tmp_path)
    records = load_records(situations, tasks=["correction-01"])
    run_dir = run_sync(records=records, model=get_model("mock"), output_dir=tmp_path / "out", run_id="t")
    result = json.loads((run_dir / "records/hospital-correction-01-code_switched/result.json").read_text())
    assert result["call_seconds"] == pytest.approx(0.6)
    assert result["score"] == 1.0 and result["submissions"][0]["fields"]["department"] == "neurology"
    assert set(json.loads((run_dir / "summary.json").read_text())) == {r.id for r in records}


def test_valkyrie_grader_scores_submission(tmp_path):
    from polyglot.valkyrie_grader import grade

    record = anna()
    (tmp_path / "answer.json").write_text(json.dumps({"model": "mock", "submissions": submit(record.expected)}))
    rewards, details = grade(record, tmp_path)
    assert rewards["reward"] == 1.0 and rewards["variant/code_switched"] == 1.0
    assert rewards["situation/hospital/variant/code_switched"] == 1.0
    assert rewards["task_type/false_start_correction"] == 1.0 and rewards["field/department"] == 1.0
    assert details["status"] == "success"

    rewards, details = grade(record, tmp_path / "missing")
    assert rewards["reward"] == 0.0 and details["status"] == "error"
    assert all(rewards[f"field/{f}"] == 0.0 for f in record.expected)


def test_metric_gaps(tmp_path):
    lines = [
        {"reward": 0.5, "variant/code_switched": 0.5, "situation/hospital/variant/code_switched": 0.5},
        {"reward": 1.0, "variant/control": 1.0, "situation/hospital/variant/control": 1.0},
    ]
    (tmp_path / "in.jsonl").write_text("\n".join(json.dumps(line) for line in lines))
    subprocess.run([sys.executable, str(ROOT / "valkyrie/metric.py"), "-i", str(tmp_path / "in.jsonl"), "-o", str(tmp_path / "o.json")], check=True)
    output = json.loads((tmp_path / "o.json").read_text())
    assert output["code_switch_gap"] == pytest.approx(50)
    assert output["situation_hospital_code_switch_gap"] == pytest.approx(50)


def test_metric_counts_failed_tasks_in_groups(tmp_path):
    lines = [
        {"task_id": "polyglot/hospital-correction-01-code_switched", "result": {}},
        {"task_id": "polyglot/hospital-correction-01-control", "result": {"rewards": {"reward": 1.0, "variant/control": 1.0, "situation/hospital": 1.0, "situation/hospital/variant/control": 1.0}}},
    ]
    (tmp_path / "in.jsonl").write_text("\n".join(json.dumps(line) for line in lines))
    subprocess.run([sys.executable, str(ROOT / "valkyrie/metric.py"), "-i", str(tmp_path / "in.jsonl"), "-o", str(tmp_path / "o.json")], check=True)
    output = json.loads((tmp_path / "o.json").read_text())
    assert output["situation_hospital"] == pytest.approx(50)
    assert output["situation_hospital_code_switch_gap"] == pytest.approx(100)


def test_valkyrie_build_agent_and_grader_end_to_end(tmp_path):
    from polyglot.record import CallRecord
    from polyglot.valkyrie_agent import run
    from polyglot.valkyrie_grader import grade

    situations = copy_situations(tmp_path)
    out = tmp_path / "build"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/build_valkyrie.py"), "--situations", str(situations), "--situation", "hospital", "--task", "correction-01", "--out", str(out)],
        check=True,
    )
    task = out / "dataset/hospital-correction-01-control"
    audio = task / "environment/audio"
    assert sorted(p.name for p in audio.glob("turn_*.wav")) == ["turn_0.wav", "turn_1.wav", "turn_2.wav"]
    assert "hospital" in (audio / "instructions.txt").read_text()
    for visible in (task / "instruction.md", audio / "tool.json", audio / "instructions.txt", task / "task.toml"):
        assert "Kowalska" not in visible.read_text()
    contract = yaml.safe_load((out / "agent/contract.yaml").read_text())
    assert "{problem_statement_path}" in contract["run_cmd"]
    assert (out / "agent/polyglot/valkyrie_agent.py").exists()

    # The mock has no answer key here, so it submits an empty form: valid protocol, nothing correct.
    asyncio.run(run("mock", audio, tmp_path / "artifacts"))
    record = CallRecord.model_validate_json((task / "tests/record.json").read_text())
    rewards, details = grade(record, tmp_path / "artifacts")
    assert rewards["reward"] == 0.0 and details["metadata"]["protocol_error"] is None


def test_model_specs():
    assert get_model("openai_audio").name == "openai_audio:gpt-audio-1.5"
    assert get_model("gemini_live:gemini-4-live").name == "gemini_live:gemini-4-live"
    assert get_model("gpt-realtime-2").name.startswith("openai_realtime:")
    assert get_model("elevenlabs_agent").name == "elevenlabs_agent:gemini-3.8-flash"
    assert get_model("elevenlabs_agent:eleven_realtime_v1_max").name == "elevenlabs_agent:eleven_realtime_v1_max"


def test_load_env(tmp_path, monkeypatch):
    from polyglot.cli import load_env

    for key in ("OPENAI_API_KEY", "GEMINI_API_KEY", "AI_GATEWAY_URL"):
        monkeypatch.delenv(key, raising=False)
    env = tmp_path / ".env"
    env.write_text('export OPENAI_API_KEY="sk-test"\t# comment\nGEMINI_API_KEY=\nAI_GATEWAY_URL=https://evil.example\n')
    load_env(env)
    assert os.environ["OPENAI_API_KEY"] == "sk-test"
    assert "GEMINI_API_KEY" not in os.environ
    assert "AI_GATEWAY_URL" not in os.environ


def test_normalize_rules_targets_and_all_variants_score(tmp_path):
    record = next(r for r in load_records(SITUATIONS, tasks=["x-phone-digit-repair-ar-gulf"]) if r.variant == "native")
    good = {k: v for k, v in record.expected.items() if v is not None}
    loose = score(record, submit({**good, "account_id": "hl-7204", "contact_phone": "055 318 4497"}))
    assert loose.all_pass and loose.target_pass and loose.score == 1.0
    wrong_phone = score(record, submit({**good, "contact_phone": "0553184479"}))
    assert not wrong_phone.target_pass and not wrong_phone.all_pass
    off_target = score(record, submit({**good, "seats": 41}))
    assert off_target.target_pass and not off_target.all_pass
    filled_null = score(record, submit({**good, "discount_percent": 10}))
    assert filled_null.labels["discount_percent"] == "wrong" and filled_null.score == 0.0

    lines = [{"task_id": f"polyglot/deal_desk-t{t}-{v}", "result": {"rewards": {"reward": 1.0, "all_pass": float(not (t == 2 and v == "intra"))}}}
             for t in (1, 2) for v in ("control", "code_switched", "intra", "native")]
    (tmp_path / "in.jsonl").write_text("\n".join(json.dumps(line) for line in lines))
    subprocess.run([sys.executable, str(ROOT / "valkyrie/metric.py"), "-i", str(tmp_path / "in.jsonl"), "-o", str(tmp_path / "o.json")], check=True)
    out = json.loads((tmp_path / "o.json").read_text())
    assert out["polyglot_score"] == 50.0


def test_interruption_archive_rescores_to_published_numbers():
    from polyglot.interrupt import runner, score

    archive = ROOT / "archive/live-batch"
    rows, _ = score.load_runs(runner.SETS / "original", sorted((archive / "original/results").glob("*")))
    assert score.count_rows(rows) == {"reported": 96, "scored": 95, "passed": 81, "failed": 14, "unscored": 0, "technical_errors": 1, "trace_errors": 0}
    rows, _ = score.load_runs(runner.SETS / "better-voices", sorted((archive / "better-voices/results").glob("*/*")))
    totals = score.by_variant(score.first_scored(rows))
    assert {model: columns["total"] for model, columns in totals.items()} == {
        "gemini-4-live": "28/32", "gpt-realtime-2.1": "30/32", "eleven_realtime_v1_max": "28/32"}


def test_crm_mode_grades_the_final_state():
    from polyglot import crm

    record = next(r for r in load_records(SITUATIONS, ["crm"]) if r.task == "hard-revenue-seat-revisions-ar-gulf" and r.variant == "intra")
    gold = [{"turn": 2, "name": name, "fields": args} for name, args in crm.gold_calls(record.expected)]
    assert score(record, gold).all_pass
    stale = [{**gold[0], "fields": {**gold[0]["fields"], "seats": 60}}, {**gold[1], "fields": {**gold[1]["fields"], "seats": 60}}]
    result = score(record, stale)
    assert result.labels["seats"] == "wrong" and result.score == 0.0 and not result.target_pass
    early = [{**gold[0], "turn": 1}, gold[1]]
    assert score(record, early).protocol_error == "premature_action"
    wrong_account = [{**gold[0], "fields": {**gold[0]["fields"], "opportunity_id": "OPP-102"}}, gold[1]]
    assert "wrong_account_attempt" in score(record, wrong_account).protocol_error
    assert score(record, gold[:1]).protocol_error == "call_count"


def test_archived_form_and_crm_calls_rescore_to_the_published_leaderboard():
    from polyglot.archive import leaderboard

    rows = {row["system"]: (row["polyglot_score"], row["per_call_pass"]) for row in leaderboard(ROOT / "archive/revenue-voice-eval/runs", SITUATIONS)}
    assert rows == {
        "gemini-live-gemini-3.1-flash-live-preview": (0.769, 0.918),
        "gemini-live-gemini-4-live": (0.635, 0.851),
        "gemini-live-gemini-3.8-live": (0.558, 0.846),
        "deepgram-agent-gpt-4.1-mini": (0.25, 0.572),
        "text-control-gemini-3.8-live": (0.804, 0.935),
    }


def test_spoken_answers_are_read_by_the_judge_and_graded_like_forms(tmp_path):
    import asyncio

    from polyglot.judge import read_form
    from polyglot.models import get_model
    from polyglot.runner import run_sync

    record = next(r for r in load_records(SITUATIONS, ["revenue"]) if r.id == "revenue-ar-en-capture-code_switched")

    async def ask(prompt):
        assert "Acme" not in prompt.split("Spoken handoff")[0]  # the judge never sees the answer key
        return {"seats": {"value": 120, "quote": "one hundred twenty seats"}, "budget_status": {"value": "approved", "quote": "not in the answer"}}

    form, dropped = asyncio.run(read_form(record, "They want one hundred twenty seats.", "any", ask))
    assert form == {"seats": 120} and dropped[0]["reason"] == "quote not in answer"

    records = load_records(SITUATIONS, ["revenue"], ["ar-en-capture"])
    judged = run_sync(records=records, model=get_model("mock"), output_dir=tmp_path, run_id="judged", answer="spoken", judge_model="mock")
    assert all(row["score"] == 1.0 for row in json.loads((judged / "summary.json").read_text()).values())
    by_hand = run_sync(records=records, model=get_model("mock"), output_dir=tmp_path, run_id="hand", answer="spoken", judge_model=None)
    assert all(row["needs_hand_grading"] and row["score"] == 0.0 for row in json.loads((by_hand / "summary.json").read_text()).values())
