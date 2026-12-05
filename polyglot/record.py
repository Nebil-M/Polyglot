import json
from pathlib import Path
from typing import List, Literal, Optional

from pydantic import BaseModel

FIELDS = ("people", "request", "department", "availability", "open_questions")


class Turn(BaseModel):
    speaker: Literal["caller", "receptionist"]
    text: str


class Expected(BaseModel):
    people: str
    request: str
    department: str
    availability: str
    open_questions: str


class CallRecord(BaseModel):
    id: str
    pair_id: str
    setting: str
    task: str
    variant: Literal["code_switched", "english_only"]
    languages: List[str]
    turns: List[Turn]
    call_audio: str
    expected: Expected
    notes: Optional[str] = None

    def call_audio_path(self, base_dir: Path) -> Path:
        return (base_dir / self.call_audio).resolve()


def load_records(path: Path, record_ids: Optional[List[str]] = None) -> List[CallRecord]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    records = [CallRecord.model_validate(r) for r in data]
    if record_ids:
        wanted = set(record_ids)
        records = [r for r in records if r.id in wanted]
        missing = wanted - {r.id for r in records}
        if missing:
            raise ValueError(f"Unknown record ids: {sorted(missing)}")
    return records
