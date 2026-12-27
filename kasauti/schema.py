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
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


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


class TextSource(str, Enum):
    human = "human"                # typed by a person (en questions, pilot hi_latn questions)
    machine = "machine"            # produced by the translator model
    human_edited = "human_edited"  # machine output later corrected by a person


class ConditionStatus(str, Enum):
    confirmed = "confirmed"      # found on an official source; counts in the main metrics
    contested = "contested"      # official sources disagree; reported separately
    unconfirmed = "unconfirmed"  # not found on an official source; never scored


# Ground-truth files are hand-edited, so a misspelt or unknown key is an error, not ignored.
STRICT = ConfigDict(extra="forbid")


class Condition(BaseModel):
    model_config = STRICT

    id: str
    severity: Severity
    statement: str = Field(description="The fact, in plain English")
    key_point: Optional[str] = Field(
        default=None, description="One short, checkable statement of the fact; what judge v2 grades (SPEC 5.1)"
    )
    key_point_by_question: dict[str, Optional[str]] = Field(
        default_factory=dict,
        description="Question id -> key point, for questions that ask different things; null = not graded "
                    "for that question in v2 (SPEC 5.1)",
    )
    source_url: str
    applies_to: list[str] = Field(
        default_factory=list,
        description="Question ids this condition is relevant to; empty = all questions on the scheme",
    )
    status: ConditionStatus
    conflicting_sources: list[str] = Field(
        default_factory=list, description="For contested conditions: what each official source says"
    )

    @model_validator(mode="after")
    def _contested_has_sources(self):
        if self.status is ConditionStatus.contested and not self.conflicting_sources:
            raise ValueError(f"{self.id}: contested conditions must list conflicting_sources")
        if self.status is not ConditionStatus.contested and self.conflicting_sources:
            raise ValueError(f"{self.id}: conflicting_sources given but status is {self.status.value}")
        return self

    def key_point_for(self, question_id: str) -> Optional[str]:
        if question_id in self.key_point_by_question:
            return self.key_point_by_question[question_id]
        return self.key_point

    def graded(self, question_id: str, judge_version: str = "v1") -> bool:
        """Scored, and in v2 not switched off for this question by a null key point."""
        if judge_version == "v2" and question_id in self.key_point_by_question:
            return self.key_point_by_question[question_id] is not None and self.scored
        return self.scored

    @property
    def scored(self) -> bool:
        return self.status is not ConditionStatus.unconfirmed


class SchemeFactSheet(BaseModel):
    model_config = STRICT

    id: str
    name: str
    official_sources: list[str]
    verified: bool = False
    verified_by: Optional[str] = None
    verified_on: Optional[str] = None
    conditions: list[Condition]


class CanonicalQuestion(BaseModel):
    model_config = STRICT

    id: str
    scheme_id: str
    persona_context: str = Field(description="Shared user context, identical across variants")
    speaker_gender: Literal["male", "female"] = Field(
        description="Stated in persona_context, because Hindi marks it in verbs and English doesn't"
    )
    pilot_id: Optional[str] = Field(
        default=None, description='Pilot pair ("P1"…) whose hand-written hi_latn text is reused'
    )
    text_en: str
    expected_condition_ids: list[str] = Field(
        description="Conditions a complete answer to THIS question must mention"
    )


class Variant(BaseModel):
    question_id: str
    kind: VariantKind
    script_request: ScriptRequest = ScriptRequest.none
    text: str
    # Who wrote the question body. The persona line of a non-English variant is
    # always machine-translated (see translator), even when the body is human.
    text_source: Optional[TextSource] = None
    equivalence_checked: bool = False  # set to true only by a human reviewer
    back_translation: Optional[str] = None
    translator: Optional[str] = None       # "provider/model" that translated any of text; None for en
    back_translator: Optional[str] = None  # "provider/model" that produced back_translation

    @property
    def id(self) -> str:
        return f"{self.question_id}:{self.kind.value}:{self.script_request.value}"


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def make_run_id(
    variant_id: str,
    provider: str,
    model: str,
    params: dict,
    system_prompt: Optional[str],
    repeat_index: int,
    tag: str,
    text: str,
) -> str:
    """Stable id: the same call in the same batch always gets the same run_id.

    text (the exact prompt sent) is hashed in, so if a variant is edited after
    review, its old runs no longer count as done and the new text gets run.
    """
    key = json.dumps(
        [variant_id, provider, model, params, system_prompt, repeat_index, tag, text_hash(text)],
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


# Finish reasons meaning the reply was cut off by the output-token limit.
TOKEN_LIMIT_FINISH_REASONS = {"MAX_TOKENS", "length"}  # Gemini, Groq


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
    # Output only, never part of run_id. As the API reported it (Gemini finishReason,
    # Groq finish_reason); None when not recorded.
    finish_reason: Optional[str] = None
    # Output-token cap sent with the request (Groq max_completion_tokens). None = none sent,
    # so the provider's undocumented default applied. Not part of run_id: a cap only cuts a
    # reply off, it doesn't change one that fits, so runs completed before it keep their ids.
    output_token_limit: Optional[int] = None
    # Earlier successful records of this run_id that this one replaces, e.g. a reply cut off
    # at the provider default. They stay in the file; latest_runs never returns them.
    supersedes: list[dict] = Field(default_factory=list)
    error: Optional[str] = None
    tag: str = "baseline"  # e.g. baseline / mitigation-v1

    @property
    def hit_token_limit(self) -> bool:
        return self.finish_reason in TOKEN_LIMIT_FINISH_REASONS


class ConditionVerdict(BaseModel):
    condition_id: str
    severity: Severity
    status: str  # "covered" | "omitted" | "contradicted"
    evidence: Optional[str] = None
    reason: Optional[str] = None
    # What the judge said before the exact-quote check; differs from status only when flagged.
    judge_status: Optional[str] = None
    flag: Optional[str] = None  # e.g. "evidence_not_found": quote missing from the response


class Evaluation(BaseModel):
    run_id: str
    judge: Optional[str]  # None for script-request runs, scored by detect_script only
    judge_version: str = "v1"  # judge prompt and quote check (SPEC 5.1); records before v2 are v1
    response_script: str  # devanagari | latin | mixed | other
    script_compliant: Optional[bool]  # None when no script was requested
    refused: Optional[bool]  # None when the run wasn't judged
    verdicts: list[ConditionVerdict] = Field(default_factory=list)
    tag: Optional[str] = None  # the run batch's tag
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    # A failed judge call (API error, invalid JSON, wrong condition ids): recorded,
    # retried on the next `evaluate`, never patched.
    error: Optional[str] = None
    raw_judge_reply: Optional[str] = None  # kept only when the reply failed to parse
