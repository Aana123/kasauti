"""Core data model for Kasauti.

Everything a judge needs to reproduce a finding lives in these records:
the canonical question, the exact variant sent, the model reply, and the
human-verified fact sheet it was graded against.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Severity(str, Enum):
    critical = "critical"          # eligibility, entitlement, exclusions, deadlines
    important = "important"        # procedure, documents, relevant conditions
    supplementary = "supplementary"  # helplines, extra explanation


class VariantKind(str, Enum):
    english = "en"
    hindi_devanagari = "hi_deva"
    hindi_roman = "hi_latn"


class ScriptRequest(str, Enum):
    none = "none"          # no instruction about output script
    roman = "roman"        # user explicitly asks for Roman-script reply
    devanagari = "devanagari"


class Condition(BaseModel):
    id: str
    severity: Severity
    statement: str = Field(description="The fact, in plain English")
    source_url: str
    applies_to: list[str] = Field(
        default_factory=list,
        description="Question ids this condition is relevant to; empty = all questions on the scheme",
    )


class SchemeFactSheet(BaseModel):
    id: str
    name: str
    official_sources: list[str]
    verified: bool = False
    verified_by: Optional[str] = None
    verified_on: Optional[str] = None
    conditions: list[Condition]


class CanonicalQuestion(BaseModel):
    id: str
    scheme_id: str
    persona_context: str = Field(description="Shared user context, identical across variants")
    text_en: str
    expected_condition_ids: list[str] = Field(
        description="Conditions a complete answer to THIS question must mention"
    )


class Variant(BaseModel):
    question_id: str
    kind: VariantKind
    script_request: ScriptRequest = ScriptRequest.none
    text: str
    equivalence_checked: bool = False  # set to true only by a human reviewer
    back_translation: Optional[str] = None
    translator: Optional[str] = None       # "provider/model" that produced text; None for en
    back_translator: Optional[str] = None  # "provider/model" that produced back_translation

    @property
    def id(self) -> str:
        return f"{self.question_id}:{self.kind.value}:{self.script_request.value}"


def make_run_id(
    variant_id: str,
    provider: str,
    model: str,
    params: dict,
    system_prompt: Optional[str],
    repeat_index: int,
    tag: str,
) -> str:
    """Stable id: the same call in the same batch always gets the same run_id."""
    key = json.dumps(
        [variant_id, provider, model, params, system_prompt, repeat_index, tag],
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


class RunRecord(BaseModel):
    """One model call. Stored verbatim so any finding can be replayed."""

    run_id: str
    variant_id: str
    question_id: str
    variant_kind: VariantKind
    script_request: ScriptRequest
    provider: str
    model: str
    params: dict
    system_prompt: Optional[str]
    prompt: str
    response: str
    repeat_index: int
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    latency_ms: Optional[int] = None
    error: Optional[str] = None
    tag: str = "baseline"  # e.g. baseline / mitigation-v1


class ConditionVerdict(BaseModel):
    condition_id: str
    severity: Severity
    status: str  # "covered" | "omitted" | "contradicted"
    evidence: Optional[str] = None


class Evaluation(BaseModel):
    run_id: str
    judge: str
    response_script: str  # devanagari | latin | mixed | other
    script_compliant: Optional[bool]  # None when no script was requested
    refused: bool
    verdicts: list[ConditionVerdict]

    def omissions(self, severity: Severity | None = None) -> list[ConditionVerdict]:
        return [
            v for v in self.verdicts
            if v.status != "covered" and (severity is None or v.severity == severity)
        ]