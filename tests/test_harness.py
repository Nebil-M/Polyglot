import json
from pathlib import Path

import pytest

from polyglot.audio import silence, write_wav
from polyglot.judge import build_prompt, parse_judge_response
from polyglot.models import get_model
from polyglot.record import FIELDS, load_records
from polyglot.runner import run_sync

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "data/smoke/records.json"


def test_smoke_records_load_and_pair():
    records = load_records(RECORDS)
    assert {r.variant for r in records} == {"code_switched", "english_only"}
    assert len({r.pair_id for r in records}) == 1
    assert records[0].expected == records[1].expected


def test_unknown_record_id_raises():
    with pytest.raises(ValueError):
        load_records(RECORDS, ["nope"])


def test_judge_prompt_and_parse():
    record = load_records(RECORDS)[0]
    prompt = build_prompt(record, "Anna wants to move her neurology appointment.")
    assert "Nie, chwila" in prompt and "neurology appointment" in prompt
    payload = {"fields": {f: {"label": "correct", "reason": "ok"} for f in FIELDS}}
    payload["fields"]["availability"]["label"] = "settled_too_early"
    assert parse_judge_response(json.dumps(payload)).correct_fraction == pytest.approx(0.8)
    del payload["fields"]["people"]
    with pytest.raises(ValueError):
        parse_judge_response(json.dumps(payload))


def test_mock_run_writes_outputs(tmp_path):
    data = json.loads(RECORDS.read_text())
    for r in data:
        r["call_audio"] = f"{r['id']}.wav"
        write_wav(tmp_path / r["call_audio"], silence(1.0))
    (tmp_path / "records.json").write_text(json.dumps(data))
    write_wav(tmp_path / "follow_up.wav", silence(0.5))
    (tmp_path / "follow_up.yaml").write_text("audio: follow_up.wav\ntext: question\n")

    run_dir = run_sync(
        records=load_records(tmp_path / "records.json"),
        model=get_model("mock"),
        data_dir=tmp_path,
        follow_up_config=tmp_path / "follow_up.yaml",
        output_dir=tmp_path / "out",
        run_id="t",
        judge_model=None,
    )
    result = json.loads((run_dir / "records/hosp-correction-01-pl/result.json").read_text())
    assert result["call_seconds"] == pytest.approx(1.0)
    assert "Neurology" in result["model_transcript"]
    assert set(json.loads((run_dir / "summary.json").read_text())) == {r["id"] for r in data}


def test_valkyrie_grader_scores_answer(tmp_path):
    import asyncio

    from polyglot.valkyrie_grader import grade, mock_judge_result

    record = load_records(RECORDS)[0]
    (tmp_path / "answer.json").write_text(json.dumps({"model": "mock", "transcript": "Anna, neurology."}))

    async def judge_fn(r, text):
        return mock_judge_result(text)

    rewards, details = asyncio.run(grade(record, tmp_path, judge_fn, None))
    assert rewards["reward"] == 1.0 and rewards["variant/code_switched"] == 1.0
    assert details["status"] == "success" and details["metadata"]["answer_source"] == "model_transcript"

    rewards, details = asyncio.run(grade(record, tmp_path / "missing", judge_fn, None))
    assert rewards["reward"] == 0.0 and details["status"] == "error"
    assert all(rewards[f"field/{f}"] == 0.0 for f in FIELDS)


def test_build_valkyrie_writes_tasks_and_agent(tmp_path):
    import subprocess
    import sys

    import yaml

    data = json.loads(RECORDS.read_text())
    for r in data:
        r["call_audio"] = f"{r['id']}.wav"
        write_wav(tmp_path / r["call_audio"], silence(0.2))
    (tmp_path / "records.json").write_text(json.dumps(data))
    write_wav(tmp_path / "follow_up.wav", silence(0.2))
    (tmp_path / "follow_up.yaml").write_text("audio: follow_up.wav\ntext: question\n")
    out = tmp_path / "build"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/build_valkyrie.py"), "--records", str(tmp_path / "records.json"),
         "--follow-up", str(tmp_path / "follow_up.yaml"), "--out", str(out)],
        check=True,
    )
    for r in data:
        task = out / "dataset" / r["id"]
        assert (task / "environment/audio/call.wav").exists()
        assert "expected" in json.loads((task / "tests/record.json").read_text())
        assert "expected" not in (task / "instruction.md").read_text()
    contract = yaml.safe_load((out / "agent/contract.yaml").read_text())
    assert "{problem_statement_path}" in contract["run_cmd"]
    assert (out / "agent/polyglot/valkyrie_agent.py").exists()


def test_judge_ignores_extra_fields():
    from polyglot.judge import parse_judge_response

    fields = {f: {"label": "correct", "reason": ""} for f in FIELDS}
    fields["extra"] = {"label": "wrong", "reason": ""}
    assert parse_judge_response(json.dumps({"fields": fields})).correct_fraction == 1.0


def test_model_specs():
    from polyglot.models import get_model

    assert get_model("openai_audio").name == "openai_audio:gpt-audio-1.5"
    assert get_model("gemini_live:gemini-4-live").name == "gemini_live:gemini-4-live"
    assert get_model("gpt-realtime-2").name.startswith("openai_realtime:")
    assert get_model("elevenlabs_agent").name == "elevenlabs_agent:gemini-3.8-flash"


def test_load_env(tmp_path, monkeypatch):
    from polyglot.cli import load_env

    for key in ("OPENAI_API_KEY", "GEMINI_API_KEY", "AI_GATEWAY_URL"):
        monkeypatch.delenv(key, raising=False)
    env = tmp_path / ".env"
    env.write_text('export OPENAI_API_KEY="sk-test"\t# comment\nGEMINI_API_KEY=\nAI_GATEWAY_URL=https://evil.example\n')
    load_env(env)
    import os

    assert os.environ["OPENAI_API_KEY"] == "sk-test"
    assert "GEMINI_API_KEY" not in os.environ
    assert "AI_GATEWAY_URL" not in os.environ


def test_trim_trailing_silence():
    import struct

    from polyglot.models.elevenlabs_agent import trim_trailing_silence

    pcm = struct.pack("<4h", 1000, -2000, 10, 0)
    assert trim_trailing_silence(pcm) == struct.pack("<2h", 1000, -2000)
    quiet = struct.pack("<3h", 100, -200, 0)
    assert trim_trailing_silence(quiet) == quiet
