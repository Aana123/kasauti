"""Loading ground truth (YAML) and appending/reading records (JSONL).

JSONL files under runs/ and evals/ are append-only: we never rewrite a
line, so every stored response stays exactly as the model returned it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator, Type, TypeVar, Union

import yaml
from pydantic import BaseModel

from kasauti.schema import CanonicalQuestion, SchemeFactSheet

M = TypeVar("M", bound=BaseModel)
PathLike = Union[str, Path]


def load_yaml(path: PathLike):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_fact_sheet(path: PathLike) -> SchemeFactSheet:
    return SchemeFactSheet.model_validate(load_yaml(path))


def load_fact_sheets(directory: PathLike) -> dict[str, SchemeFactSheet]:
    sheets = [load_fact_sheet(p) for p in sorted(Path(directory).glob("*.yaml"))]
    return {s.id: s for s in sheets}


def load_questions(path: PathLike) -> list[CanonicalQuestion]:
    return [CanonicalQuestion.model_validate(q) for q in load_yaml(path) or []]


def append_jsonl(path: PathLike, record: BaseModel) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        # ensure_ascii=False keeps Devanagari readable in the stored file.
        f.write(json.dumps(record.model_dump(mode="json"), ensure_ascii=False) + "\n")


def read_jsonl(path: PathLike, model: Type[M]) -> Iterator[M]:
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
