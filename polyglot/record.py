from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Union

import yaml
from pydantic import BaseModel, model_validator

Variant = Literal["code_switched", "control"]
PartSpec = Union[Literal["text", "list"], List[str]]


class FieldSpec(BaseModel):
    description: str
    parts: Dict[str, PartSpec]
    settled_value: Dict[str, str] = {}
    tentative_of: Dict[str, str] = {}
    allow_extra: List[str] = []


class FollowUp(BaseModel):
    text: str
    audio: str
    voice: Optional[str] = None


class Situation(BaseModel):
    name: str
    speakers: Dict[str, str]
    role: str
    follow_up: FollowUp
    fields: Dict[str, FieldSpec]


class Turn(BaseModel):
    speaker: str
    text: str


class CallRecord(BaseModel):
    """One call to play to a model: a task's code-switched or control variant, with everything needed to grade it."""

    id: str
    situation: str
    task: str
    task_type: str
    pair_id: str
    variant: Variant
    languages: List[str]
    turns: List[Turn]
    call_audio: str
    follow_up_audio: str
    follow_up_text: str
    role: str
    fields: Dict[str, FieldSpec]
    expected: Dict[str, Dict[str, Any]]
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _expected_matches_fields(self) -> "CallRecord":
        if set(self.expected) != set(self.fields):
            raise ValueError(f"{self.id}: expected fields {sorted(self.expected)} != scored fields {sorted(self.fields)}")
        for name, spec in self.fields.items():
            value = self.expected[name]
            if set(value) != set(spec.parts):
                raise ValueError(f"{self.id}: {name} needs parts {sorted(spec.parts)}, got {sorted(value)}")
            for part, kind in spec.parts.items():
                v = value[part]
                ok = (
                    isinstance(v, list) and all(isinstance(i, str) for i in v)
                    if kind == "list"
                    else v in kind if isinstance(kind, list) else isinstance(v, str)
                )
                if not ok:
                    raise ValueError(f"{self.id}: {name}.{part}={v!r} does not fit {kind}")
        return self


def _read_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_situation(directory: Path) -> Situation:
    return Situation.model_validate(_read_yaml(directory / "situation.yaml"))


def load_task(situation_dir: Path, task_path: Path, task_types: Dict[str, str]) -> List[CallRecord]:
    situation = load_situation(situation_dir)
    task = _read_yaml(task_path)
    name = situation_dir.name
    if task["task_type"] not in task_types:
        raise ValueError(f"{task_path}: unknown task_type {task['task_type']!r}; add it to task_types.yaml")
    unknown = set(task["expected"]) - set(situation.fields)
    if unknown:
        raise ValueError(f"{task_path}: fields {sorted(unknown)} are not in {name}/situation.yaml")
    records = []
    for variant, spec in task["variants"].items():
        turns = [Turn(speaker=s, text=t) for turn in spec["turns"] for s, t in turn.items()]
        bad = {t.speaker for t in turns} - set(situation.speakers)
        if bad:
            raise ValueError(f"{task_path}: speakers {sorted(bad)} are not in {name}/situation.yaml")
        audio = spec.get("audio", f"audio/{task_path.stem}-{variant}.wav")
        records.append(
            CallRecord(
                id=f"{name}-{task_path.stem}-{variant}",
                situation=name,
                task=task_path.stem,
                task_type=task["task_type"],
                pair_id=f"{name}-{task_path.stem}",
                variant=variant,
                languages=spec["languages"],
                turns=turns,
                call_audio=str((situation_dir / audio).resolve()),
                follow_up_audio=str((situation_dir / situation.follow_up.audio).resolve()),
                follow_up_text=situation.follow_up.text,
                role=situation.role,
                fields={f: situation.fields[f] for f in task["expected"]},
                expected=task["expected"],
                notes=task.get("notes"),
            )
        )
    return records


def load_records(
    situations_dir: Path, situations: Optional[List[str]] = None, tasks: Optional[List[str]] = None
) -> List[CallRecord]:
    """Load every task's variants, optionally only some situations (`hospital`) or tasks (`correction-01`)."""
    task_types = _read_yaml(situations_dir / "task_types.yaml")
    names = situations or sorted(p.name for p in situations_dir.iterdir() if (p / "situation.yaml").exists())
    records = []
    for name in names:
        directory = situations_dir / name
        if not (directory / "situation.yaml").exists():
            raise ValueError(f"Unknown situation {name!r}")
        for task_path in sorted((directory / "tasks").glob("*.yaml")):
            if not tasks or task_path.stem in tasks:
                records.extend(load_task(directory, task_path, task_types))
    if tasks:
        missing = set(tasks) - {r.task for r in records}
        if missing:
            raise ValueError(f"Unknown tasks: {sorted(missing)}")
    return records
