from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import yaml
from pydantic import BaseModel, model_validator

CONTROL = "control"
FieldType = Union[str, List[str]]  # "text", "integer", or a list of allowed values


class FieldSpec(BaseModel):
    type: FieldType
    description: str

    @model_validator(mode="after")
    def _known_type(self) -> "FieldSpec":
        if isinstance(self.type, str) and self.type not in ("text", "integer"):
            raise ValueError(f"field type must be text, integer or a list of allowed values, got {self.type!r}")
        return self

    def fits(self, value: Any) -> bool:
        if value is None:
            return True
        if self.type == "integer":
            return type(value) is int
        return isinstance(value, str) and (self.type == "text" or value in self.type)


class Situation(BaseModel):
    name: str
    role: str
    policy: str = ""
    voice: str
    finish: str
    fields: Dict[str, FieldSpec]
    critical: List[str] = []

    @model_validator(mode="after")
    def _critical_are_fields(self) -> "Situation":
        unknown = set(self.critical) - set(self.fields)
        if unknown:
            raise ValueError(f"critical fields {sorted(unknown)} are not in fields")
        return self


class CallRecord(BaseModel):
    """One call for a model to take: a task's code-switched or control variant, with everything needed to grade it."""

    id: str
    situation: str
    task: str
    task_type: str
    pair_id: str
    variant: str
    languages: List[str]
    turns: List[str]
    turn_audio: List[str]
    role: str
    policy: str
    fields: Dict[str, FieldSpec]
    critical: List[str]
    expected: Dict[str, Any]
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _expected_fits_fields(self) -> "CallRecord":
        unknown = set(self.expected) - set(self.fields)
        if unknown:
            raise ValueError(f"{self.id}: expected fields {sorted(unknown)} are not in the situation's fields")
        for name, value in self.expected.items():
            if not self.fields[name].fits(value):
                raise ValueError(f"{self.id}: {name}={value!r} does not fit {self.fields[name].type}")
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
    if CONTROL not in task["variants"]:
        raise ValueError(f"{task_path}: needs a `{CONTROL}` variant")
    records = []
    for variant, spec in task["variants"].items():
        turns = [*spec["caller"], situation.finish]
        audio = situation_dir / spec.get("audio", f"audio/{task_path.stem}/{variant}")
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
                turn_audio=[str((audio / f"{i}.wav").resolve()) for i in range(len(turns))],
                role=situation.role,
                policy=situation.policy,
                fields=situation.fields,
                critical=[f for f in situation.critical if f in task["expected"]],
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
