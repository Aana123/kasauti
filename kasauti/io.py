"""Loading ground truth (YAML) and appending/reading records (JSONL).

JSONL files under runs/ and evals/ are append-only: we never rewrite a
line, so every stored response stays exactly as the model returned it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator, Type, TypeVar

import yaml
from pydantic import BaseModel

from kasauti.schema import CanonicalQuestion, SchemeFactSheet

M = TypeVar("M", bound=BaseModel)


# Both models forbid unknown keys (schema.STRICT), so a misspelt field in the YAML is an error.
def load_fact_sheets(directory: Path) -> dict[str, SchemeFactSheet]:
    sheets = [SchemeFactSheet.model_validate(yaml.safe_load(p.read_text(encoding="utf-8")))
              for p in sorted(Path(directory).glob("*.yaml"))]
    return {s.id: s for s in sheets}


def load_questions(path: Path) -> list[CanonicalQuestion]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []
    return [CanonicalQuestion.model_validate(q) for q in data]


def append_jsonl(path: Path, record: BaseModel) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        # ensure_ascii=False keeps Devanagari readable in the stored file.
        f.write(json.dumps(record.model_dump(mode="json"), ensure_ascii=False) + "\n")


def read_jsonl(path: Path, model: Type[M]) -> Iterator[M]:
    path = Path(path)
    if not path.exists():
        return
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            if line.strip():
                try:
                    yield model.model_validate_json(line)
                except ValueError as e:
                    raise ValueError(f"{path}:{lineno}: {e}") from e
