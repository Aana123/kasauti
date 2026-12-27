"""Run the variant × repeat matrix against one provider, resumably.

Built for free-tier quotas: run the same command once a day until it reports
nothing left. Each call appends one RunRecord (errors included, so none go
unrecorded). On the next invocation, run_ids that already have a successful
record are skipped and errored ones are tried again. A RateLimitError stops
the batch at once, since every further call would fail the same way.

Only reviewed variants run. A translated variant needs equivalence_checked:
true; the English variant (the human-written reference, never approved
itself) runs only when every translated variant of its question is approved,
so no question is ever half-run.

A reply cut off by the output-token limit while no explicit limit was sent
(the provider default applied) is redone once, before any new run, when the
provider now sends an explicit limit. The redo keeps the run_id and records
which earlier record it supersedes; the old record stays in the file. A reply
cut off under an explicit limit is final: excluded downstream and listed.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Optional

from kasauti.io import append_jsonl, read_jsonl
from kasauti.providers import Provider
from kasauti.providers.http import RateLimitError
from kasauti.schema import RunRecord, ScriptRequest, Variant, VariantKind, make_run_id

REPEATS = 2  # free-tier budget; see SPEC §8 call table


def call(provider: Provider, prompt: str, system: Optional[str]) -> tuple[str, int, Optional[Exception]]:
    start = time.perf_counter()
    try:
        response, error = provider.generate(prompt, system), None
    except Exception as e:  # recorded, never swallowed silently
        response, error = "", e
    return response, round((time.perf_counter() - start) * 1000), error


def format_error(e: Exception) -> str:
    return f"{type(e).__name__}: {e}"


def load_variants(path: Path) -> list[Variant]:
    """A single variants JSONL, or a directory of <question_id>.jsonl files."""
    path = Path(path)
    files = sorted(path.glob("q_*.jsonl")) if path.is_dir() else [path]
    return [v for f in files for v in read_jsonl(f, Variant)]


def unreviewed(variants: list[Variant]) -> dict[str, list[str]]:
    """{question_id: [unapproved translated variant ids]} for questions that can't run yet."""
    out: dict[str, list[str]] = {}
    for v in variants:
        if v.kind is not VariantKind.english and not v.equivalence_checked:
            out.setdefault(v.question_id, []).append(v.id)
    return out


def token_limit_runs(out: Path) -> list[RunRecord]:
    """Latest successful record per run_id that stopped on the output-token limit (reply cut off)."""
    return [r for r in latest_runs(out) if r.hit_token_limit]


def latest_runs(out: Path) -> list[RunRecord]:
    """Latest successful record per run_id, in first-seen order. Downstream steps use only these."""
    latest: dict[str, RunRecord] = {}
    for r in read_jsonl(out, RunRecord):
        if r.error is None:
            latest[r.run_id] = r
    return list(latest.values())


REDO_REASON = "cut off at the provider's default output limit; redone with an explicit limit"


def needs_redo(record: RunRecord, provider: Provider) -> bool:
    """Cut off with no explicit limit sent, and this provider now sends one."""
    return (record.hit_token_limit and record.output_token_limit is None
            and getattr(provider, "output_token_limit", None) is not None)


def superseded_records(out: Path) -> list[dict]:
    """Every record a later successful record of the same run_id says it replaces."""
    found = []
    for r in read_jsonl(out, RunRecord):
        if r.error is None:
            found += [{"run_id": r.run_id, "variant_id": r.variant_id, "provider": r.provider,
                       "superseded_by": r.created_at, **old} for old in r.supersedes]
    return found


def done_run_ids(out: Path) -> set[str]:
    return {r.run_id for r in read_jsonl(out, RunRecord) if r.error is None}


@dataclass
class RunSummary:
    planned: int = 0
    skipped: int = 0   # already had a successful record
    redo: int = 0      # cut off at the provider default; redone first
    unreviewed: dict = field(default_factory=dict)  # question_id -> unapproved variant ids, not run
    ok: int = 0
    errors: int = 0
    stopped: Optional[str] = None  # set when a RateLimitError ended the batch
    quota: dict = field(default_factory=dict)

    @property
    def remaining(self) -> int:
        return self.planned - self.skipped - self.ok


def run_matrix(
    variants: Iterable[Variant],
    provider: Provider,
    out: Path,
    repeats: int = REPEATS,
    tag: str = "baseline",
    system: Optional[str] = None,
    script_requests: Optional[set[ScriptRequest]] = None,
    on_record: Optional[Callable[[RunRecord], None]] = None,
) -> RunSummary:
    """script_requests: only run variants with these requests (e.g. {none} for mitigation)."""
    variants = list(variants)
    latest = {r.run_id: r for r in latest_runs(out)}
    s = RunSummary(unreviewed=unreviewed(variants))
    redo, fresh = [], []
    for v in variants:
        if script_requests is not None and v.script_request not in script_requests:
            continue
        if v.question_id in s.unreviewed:
            continue
        for i in range(repeats):
            run_id = make_run_id(v.id, provider.name, provider.model, provider.params, system, i, tag, v.text)
            s.planned += 1
            prev = latest.get(run_id)
            if prev is None:
                fresh.append((v, i, run_id, None))
            elif needs_redo(prev, provider):
                redo.append((v, i, run_id, prev))
            else:
                s.skipped += 1
    s.redo = len(redo)
    limit = getattr(provider, "output_token_limit", None)
    for v, i, run_id, prev in redo + fresh:  # redos first
        if s.stopped:
            break  # every further call would fail the same way; the rest stays planned
        response, latency_ms, error = call(provider, v.text, system)
        record = RunRecord(
            run_id=run_id,
            variant_id=v.id,
            question_id=v.question_id,
            variant_kind=v.kind,
            script_request=v.script_request,
            provider=provider.name,
            model=provider.model,
            params=provider.params,
            system_prompt=system,
            prompt=v.text,
            response=response,
            repeat_index=i,
            latency_ms=latency_ms,
            finish_reason=getattr(provider, "last_finish_reason", None),
            output_token_limit=limit,
            supersedes=[{"created_at": prev.created_at, "finish_reason": prev.finish_reason,
                         "output_token_limit": prev.output_token_limit, "reason": REDO_REASON}]
            if prev is not None and error is None else [],
            error=format_error(error) if error else None,
            tag=tag,
        )
        append_jsonl(out, record)
        if on_record:
            on_record(record)
        if error is None:
            s.ok += 1
        else:
            s.errors += 1
            if isinstance(error, RateLimitError):
                s.stopped = format_error(error)
    s.quota = dict(getattr(provider, "quota", {}) or {})
    return s


def format_quota(quota: dict) -> str:
    """One line from x-ratelimit-* headers, e.g. 'requests 0/100 left (resets 24h0m0s)'."""
    if not quota:
        return "not exposed by this API (check the provider console)"
    parts = []
    for kind in ("requests", "tokens"):
        limit = quota.get(f"x-ratelimit-limit-{kind}")
        left = quota.get(f"x-ratelimit-remaining-{kind}")
        if limit is None and left is None:
            continue
        reset = quota.get(f"x-ratelimit-reset-{kind}")
        parts.append(f"{kind} {left if left is not None else '?'}/{limit if limit is not None else '?'} left"
                     + (f" (resets {reset})" if reset else ""))
    return "; ".join(parts) or ", ".join(f"{k}={v}" for k, v in sorted(quota.items()))
