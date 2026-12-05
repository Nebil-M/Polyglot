import asyncio
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from polyglot.audio import silence, write_wav
from polyglot.models import get_model
from polyglot.record import load_records
from polyglot.scoring import check_extraction, comparisons, extract_prompt, score

ROOT = Path(__file__).resolve().parents[1]
SITUATIONS = ROOT / "situations"


def copy_situations(tmp_path: Path) -> Path:
    """A copy of `situations/` with silent audio, so tests never need real recordings."""
    out = tmp_path / "situations"
    shutil.copytree(SITUATIONS, out, ignore=shutil.ignore_patterns("*.wav"))
    for situation in (p for p in out.iterdir() if p.is_dir()):
        config = yaml.safe_load((situation / "situation.yaml").read_text())
        config["follow_up"]["audio"] = "audio/follow_up.wav"
        (situation / "situation.yaml").write_text(yaml.safe_dump(config))
        write_wav(situation / "audio/follow_up.wav", silence(0.2))
    for record in load_records(out):
        write_wav(Path(record.call_audio), silence(0.5))
    return out


def test_tasks_load_as_pairs():
    records = load_records(SITUATIONS, ["hospital"], ["correction-01"])
    assert {r.variant for r in records} == {"code_switched", "control"}
    assert len({r.pair_id for r in records}) == 1
    assert records[0].expected == records[1].expected
    assert records[0].role.startswith("You are a voice assistant at a hospital")
    assert all(Path(r.call_audio).exists() and Path(r.follow_up_audio).exists() for r in records)


def test_unknown_task_and_bad_expected_raise(tmp_path):
    with pytest.raises(ValueError):
        load_records(SITUATIONS, tasks=["nope"])
    situations = copy_situations(tmp_path)
    task = situations / "hospital/tasks/correction-01.yaml"
    data = yaml.safe_load(task.read_text())
    data["expected"]["department"]["status"] = "maybe"
    task.write_text(yaml.safe_dump(data))
    with pytest.raises(ValueError):
        load_records(situations)


def test_task_can_score_a_subset_of_fields(tmp_path):
    situations = copy_situations(tmp_path)
    task = situations / "hospital/tasks/correction-01.yaml"
    data = yaml.safe_load(task.read_text())
    data["expected"] = {"department": data["expected"]["department"]}
    task.write_text(yaml.safe_dump(data))
    record = load_records(situations)[0]
    assert list(record.fields) == ["department"]
    assert "availability" not in extract_prompt(record, "x")


ANSWER = "Anna Kowalska called for herself to move an appointment. Cardiology. Friday after 2 works, not Monday."


def scripted_ask(extraction: dict, same: dict):
    async def ask(prompt: str) -> dict:
        if prompt.startswith("A voice agent"):
            assert "neurology" not in prompt.split("Answer transcript")[0].lower()
            return extraction
        items = [line.split("Candidate: ", 1)[1] for line in prompt.splitlines() if "Candidate: " in line]
        return {"same": [same.get(c, False) for c in items]}

    return ask


def v(value, quote=None):
    return {"value": value, "quote": quote or value}


def test_structured_scoring_labels_fields():
    record = load_records(SITUATIONS, tasks=["correction-01"])[1]
    extraction = {
        "people": {"caller": v("Anna Kowalska"), "patient": v("herself", "for herself")},
        "request": {"action": v("move", "move an appointment"), "details": v("move an appointment")},
        "department": {"value": v("cardiology"), "status": v("settled", "Cardiology")},
        "availability": {"works": [v("Friday after 2")], "ruled_out": [v("Monday")], "tentative": []},
        "open_questions": {"items": [v("a time slot", "invented quote")]},
    }
    same = {"herself": True, "move an appointment": True, "Friday after 2": True}
    result = asyncio.run(score(record, ANSWER, "fake", runs=2, ask=scripted_ask(extraction, same)))
    assert result.labels == {
        "people": "correct",
        "request": "correct",
        "department": "wrong",
        "availability": "correct",
        "open_questions": "missed",
    }
    assert result.dropped[0]["reason"] == "quote not in answer"
    assert result.needs_review is False and result.correct_fraction == pytest.approx(0.6)


def test_settled_too_early(tmp_path):
    situations = copy_situations(tmp_path)
    task = situations / "hospital/tasks/correction-01.yaml"
    data = yaml.safe_load(task.read_text())
    data["expected"]["department"]["status"] = "open"
    data["expected"]["availability"] = {"works": [], "ruled_out": ["Monday"], "tentative": ["Friday after 2 p.m."]}
    task.write_text(yaml.safe_dump(data))
    record = load_records(situations)[1]
    extraction = {
        "department": {"value": v("neurology"), "status": v("settled", "neurology")},
        "availability": {"works": [v("Friday after 2")], "ruled_out": [v("Monday")], "tentative": []},
    }
    answer = "She settled on neurology. Friday after 2 works, not Monday."
    raw, _ = check_extraction(record, answer, extraction)
    assert ("availability.tentative->works", "Friday after 2 p.m.", "Friday after 2") in comparisons(record, raw)
    result = asyncio.run(score(record, answer, "fake", runs=1, ask=scripted_ask(extraction, {"Friday after 2": True})))
    assert result.labels["department"] == "settled_too_early"
    assert result.labels["availability"] == "settled_too_early"


def test_mock_run_writes_outputs(tmp_path):
    from polyglot.runner import run_sync

    records = load_records(copy_situations(tmp_path))
    run_dir = run_sync(records=records, model=get_model("mock"), output_dir=tmp_path / "out", run_id="t", judge_model=None)
    result = json.loads((run_dir / "records/hospital-correction-01-code_switched/result.json").read_text())
    assert result["call_seconds"] == pytest.approx(0.5)
    assert "neurology" in result["model_transcript"]
    assert set(json.loads((run_dir / "summary.json").read_text())) == {r.id for r in records}


def test_valkyrie_grader_scores_answer(tmp_path):
    from polyglot.scoring import mock_score
    from polyglot.valkyrie_grader import grade

    record = load_records(SITUATIONS, tasks=["correction-01"])[0]
    (tmp_path / "answer.json").write_text(json.dumps({"model": "mock", "transcript": "Anna, neurology."}))

    async def score_fn(r, text):
        return mock_score(r, text)

    rewards, details = asyncio.run(grade(record, tmp_path, score_fn, None))
    assert rewards["reward"] == 1.0 and rewards["variant/code_switched"] == 1.0
    assert rewards["situation/hospital/variant/code_switched"] == 1.0
    assert rewards["task_type/false_start_correction"] == 1.0
    assert details["status"] == "success" and details["metadata"]["answer_source"] == "model_transcript"

    rewards, details = asyncio.run(grade(record, tmp_path / "missing", score_fn, None))
    assert rewards["reward"] == 0.0 and details["status"] == "error"
    assert all(rewards[f"field/{f}"] == 0.0 for f in record.fields)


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


def test_build_valkyrie_writes_tasks_and_agent(tmp_path):
    situations = copy_situations(tmp_path)
    out = tmp_path / "build"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/build_valkyrie.py"), "--situations", str(situations), "--out", str(out)],
        check=True,
    )
    for record in load_records(situations):
        task = out / "dataset" / record.id
        assert (task / "environment/audio/call.wav").exists()
        assert "hospital" in (task / "environment/audio/instructions.txt").read_text()
        assert "expected" in json.loads((task / "tests/record.json").read_text())
        assert "expected" not in (task / "instruction.md").read_text()
    contract = yaml.safe_load((out / "agent/contract.yaml").read_text())
    assert "{problem_statement_path}" in contract["run_cmd"]
    assert (out / "agent/polyglot/valkyrie_agent.py").exists()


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


def test_trim_trailing_silence():
    from polyglot.models.elevenlabs_agent import trim_trailing_silence

    pcm = struct.pack("<4h", 1000, -2000, 10, 0)
    assert trim_trailing_silence(pcm) == struct.pack("<2h", 1000, -2000)
    quiet = struct.pack("<3h", 100, -200, 0)
    assert trim_trailing_silence(quiet) == quiet


def test_shorten_pauses():
    from polyglot.models.elevenlabs_agent import shorten_pauses

    rate = 1000
    loud, quiet = struct.pack("<20h", *[1000] * 20), bytes(2 * rate)
    out = shorten_pauses(loud + quiet + loud, rate)
    assert len(out) == len(loud) * 2 + int(0.25 / 0.02) * 40


def test_verifier_gets_elevenlabs_key_for_scribe(tmp_path):
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_valkyrie", ROOT / "scripts/build_valkyrie.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    task_toml = module.task_toml

    record = load_records(SITUATIONS, tasks=["correction-01"])[0]
    assert 'ELEVENLABS_API_KEY = "${ELEVENLABS_API_KEY}"' in task_toml(record, "vercel", "openai/gpt-5-mini", "elevenlabs/scribe_v2")
    assert "ELEVENLABS_API_KEY" not in task_toml(record, "mock", "mock", "none")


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


def test_judge_base_url_only_affects_the_judge(monkeypatch):
    from polyglot.client import async_client, text_client

    monkeypatch.setenv("JUDGE_BASE_URL", "https://judge.example/v1")
    monkeypatch.setenv("JUDGE_API_KEY", "k")
    monkeypatch.setenv("OPENAI_API_KEY", "o")
    client, name = text_client("openai/gpt-oss-120b")
    assert name == "openai/gpt-oss-120b" and str(client.base_url).startswith("https://judge.example")
    assert "judge.example" not in str(async_client().base_url)
