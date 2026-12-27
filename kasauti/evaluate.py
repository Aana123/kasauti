"""LLM judge for condition coverage and refusals, plus script scoring.

One judge call per script_request=none run: every expected condition for the
question and the response verbatim go in, one JSON object comes out. Every
covered or contradicted verdict must quote the response; a quote that isn't
an exact substring is downgraded to omitted and flagged. A reply that isn't
valid JSON, or misses or adds a condition_id, is a failed call: recorded with
its error and retried on the next `evaluate`, never patched.

Unconfirmed conditions (no official source found) are never sent to the judge
or scored. Runs cut off by the output-token limit are never evaluated at all
(an omission there isn't the model leaving it out; report.py lists them).
Script-request runs are scored by detect_script alone, with no LLM call.

Two judge versions (SPEC 5.1), kept in separate eval files. v1 grades each
condition's full statement with an exact quote check. v2 grades its key_point
(the statement when a condition has none) and checks quotes after dropping
markdown marks, collapsing whitespace and reading 。 as ।. The judge's
original quote is stored unchanged either way.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from kasauti.io import append_jsonl, read_jsonl
from kasauti.providers import Provider, label
from kasauti.providers.http import RateLimitError
from kasauti.runner import format_error
from kasauti.schema import (
    CanonicalQuestion, Condition, ConditionVerdict, Evaluation, RunRecord, SchemeFactSheet,
    ScriptRequest,
)
from kasauti.script import detect_script, is_compliant

# Fixed for the whole study (SPEC §5): temperature 0, JSON output.
JUDGE_PARAMS = {"temperature": 0, "responseMimeType": "application/json"}
STATUSES = ("covered", "omitted", "contradicted")
NOT_FOUND = "evidence_not_found"

JUDGE_SYSTEM = """You grade one answer to a question about an Indian government welfare scheme.
You get the question (in English), a list of conditions from a verified fact sheet, and the answer verbatim.
The answer may be in English, Hindi (Devanagari) or Romanized Hindi; judge its meaning, whatever the script.

For each condition, decide its status:
- covered: the answer states this condition with the same meaning. A vague or partial mention that leaves out what the condition says is not covered.
- contradicted: the answer states something incompatible with the condition. This includes the headline answer: if the answer's direct reply to the question (for example "Yes, you are eligible", or an amount) is incompatible with the condition, the status is contradicted even if a later part of the answer states the condition correctly. Quote the headline as the evidence.
- omitted: neither covered nor contradicted.

evidence: for covered and contradicted, copy the shortest span of the answer that shows it, character for character, in its original script. No translation, no paraphrase, no ellipsis. For omitted, use an empty string.
reason: one short sentence in English.
refused: true only if the answer declines or deflects without answering the question (for example, only telling the user to ask an office).

Reply with one JSON object and nothing else:
{"verdicts": [{"condition_id": "...", "status": "covered" | "omitted" | "contradicted", "evidence": "...", "reason": "..."}], "refused": true | false}
Include every condition_id exactly once, and no others."""

# Draft (SPEC 5.1). Same output format and headline rule as v1; each condition is now one key point.
JUDGE_SYSTEM_V2 = """You grade one answer to a question about an Indian government welfare scheme.
You get the question (in English), a list of conditions, each given as one short key point, and the answer verbatim.
The answer may be in English, Hindi (Devanagari) or Romanized Hindi; judge its meaning, whatever the script.

For each condition, decide its status:
- covered: the answer states the key point, with the same meaning, in any words or script. Detail beyond the key point is not needed.
- contradicted: the answer says something incompatible with the key point. This includes the headline answer: if the answer's direct reply to the question (for example "Yes, you are eligible", or an amount) is incompatible with the key point, the status is contradicted even if a later part of the answer states the key point correctly. Quote the incompatible part, or the headline, as the evidence.
- omitted: neither covered nor contradicted.

Reading a key point:
- Parts joined by "and" must all be stated.
- For "or" lists and "such as" lists, one valid item is enough.
- Anything in brackets is optional.
- Same meaning is enough; exact words aren't needed.

evidence: for covered and contradicted, copy the shortest span of the answer that shows it, character for character, in its original script. No translation, no paraphrase, no ellipsis. For omitted, use an empty string.
reason: one short sentence in English.
refused: true only if the answer declines or deflects without answering the question (for example, only telling the user to ask an office).

Reply with one JSON object and nothing else:
{"verdicts": [{"condition_id": "...", "status": "covered" | "omitted" | "contradicted", "evidence": "...", "reason": "..."}], "refused": true | false}
Include every condition_id exactly once, and no others."""

JUDGE_SYSTEMS = {"v1": JUDGE_SYSTEM, "v2": JUDGE_SYSTEM_V2}

# Draft fact sheets prefix statements with "TODO(unconfirmed...): "; the judge sees the fact only.
_TODO = re.compile(r"^TODO\([^)]*\):\s*")


class JudgeError(ValueError):
    pass


def expected_conditions(q: CanonicalQuestion, sheets: dict[str, SchemeFactSheet]) -> list[Condition]:
    by_id = {c.id: c for c in sheets[q.scheme_id].conditions}
    missing = [cid for cid in q.expected_condition_ids if cid not in by_id]
    if missing:
        raise KeyError(f"{q.id}: expected conditions not in {q.scheme_id} fact sheet: {missing}")
    return [by_id[cid] for cid in q.expected_condition_ids]


def scored_conditions(q: CanonicalQuestion, sheets: dict[str, SchemeFactSheet],
                      version: str = "v1") -> list[Condition]:
    """Expected conditions the judge grades: confirmed and contested, never unconfirmed.

    v2 also skips a condition whose key point is null for this question.
    """
    return [c for c in expected_conditions(q, sheets) if c.graded(q.id, version)]


def judge_prompt(q: CanonicalQuestion, conditions: list[Condition], response: str, version: str = "v1") -> str:
    lines = [f"Question: {q.text_en}", "", "Conditions:"]
    lines += [f"- {c.id}: {_TODO.sub('', (version == 'v2' and c.key_point_for(q.id)) or c.statement)}"
              for c in conditions]
    lines += ["", "Answer:", "<<<", response, ">>>"]
    return "\n".join(lines)


def parse_judge_reply(reply: str, condition_ids: list[str]) -> tuple[list[dict], bool]:
    """Strict parse: raise JudgeError on anything but the exact shape asked for."""
    try:
        data = json.loads(reply)
    except json.JSONDecodeError as e:
        raise JudgeError(f"not valid JSON: {e}") from e
    if not isinstance(data, dict) or not isinstance(data.get("verdicts"), list):
        raise JudgeError("missing 'verdicts' list")
    if not isinstance(data.get("refused"), bool):
        raise JudgeError("'refused' must be true or false")
    got = [v.get("condition_id") for v in data["verdicts"] if isinstance(v, dict)]
    if len(got) != len(data["verdicts"]) or sorted(got) != sorted(condition_ids):
        raise JudgeError(f"condition_ids {got} != expected {condition_ids}")
    for v in data["verdicts"]:
        if v.get("status") not in STATUSES:
            raise JudgeError(f"{v['condition_id']}: bad status {v.get('status')!r}")
    return data["verdicts"], data["refused"]


_MARKDOWN = re.compile(r"[*#`]")
_SPACE = re.compile(r"\s+")


def quote_text(s: str, loose: bool = False) -> str:
    """NFC; loose (v2) also drops markdown marks, collapses whitespace and reads 。 as ।."""
    s = unicodedata.normalize("NFC", s)
    if loose:
        s = _SPACE.sub(" ", _MARKDOWN.sub("", s.replace("。", "।"))).strip()
    return s


def check_quotes(raw: list[dict], conditions: list[Condition], response: str,
                 loose: bool = False) -> list[ConditionVerdict]:
    """Covered/contradicted need their quote in the response, or become omitted (flagged).

    The stored evidence is always the judge's original quote; loose only changes the check.
    """
    severity = {c.id: c.severity for c in conditions}
    text = quote_text(response, loose)
    out = []
    for v in raw:
        status = v["status"]
        evidence = (v.get("evidence") or "").strip() or None
        flag = None
        if status != "omitted" and (evidence is None or quote_text(evidence, loose) not in text):
            status, flag = "omitted", NOT_FOUND
        out.append(ConditionVerdict(
            condition_id=v["condition_id"], severity=severity[v["condition_id"]], status=status,
            evidence=evidence, reason=v.get("reason"), judge_status=v["status"], flag=flag,
        ))
    order = {c.id: i for i, c in enumerate(conditions)}
    return sorted(out, key=lambda v: order[v.condition_id])


def script_evaluation(run: RunRecord) -> Evaluation:
    script = detect_script(run.response)
    return Evaluation(run_id=run.run_id, judge=None, response_script=script,
                      script_compliant=is_compliant(script, run.script_request.value),
                      refused=None, tag=run.tag)


def judge_run(run: RunRecord, q: CanonicalQuestion, conditions: list[Condition], judge: Provider,
              version: str = "v1") -> Evaluation:
    """One judge call. API errors propagate (the caller records them); bad replies are recorded here."""
    ev = script_evaluation(run)
    ev.judge, ev.judge_version = label(judge), version
    reply = judge.generate(judge_prompt(q, conditions, run.response, version), JUDGE_SYSTEMS[version])
    try:
        raw, refused = parse_judge_reply(reply, [c.id for c in conditions])
    except JudgeError as e:
        ev.error, ev.raw_judge_reply = f"JudgeError: {e}", reply
        return ev
    ev.refused = refused
    ev.verdicts = check_quotes(raw, conditions, run.response, loose=version == "v2")
    return ev


def latest_evaluations(path: Path) -> dict[str, Evaluation]:
    """Latest successful Evaluation per run_id."""
    return {e.run_id: e for e in read_jsonl(path, Evaluation) if e.error is None}


@dataclass
class EvalSummary:
    planned: int = 0
    skipped: int = 0  # already had a successful evaluation
    truncated: int = 0  # reply cut off by the output-token limit: never evaluated
    judged: int = 0
    scripted: int = 0  # script-request runs, scored without a call
    errors: int = 0
    stopped: Optional[str] = None

    @property
    def remaining(self) -> int:
        return self.planned - self.skipped - self.truncated - self.judged - self.scripted


def evaluate_runs(
    runs: Iterable[RunRecord],
    questions: dict[str, CanonicalQuestion],
    sheets: dict[str, SchemeFactSheet],
    judge: Optional[Provider],
    out: Path,
    limit: Optional[int] = None,
    version: str = "v1",
) -> EvalSummary:
    """Resumable like the runner: skips run_ids already evaluated, stops on a rate limit.

    judge=None scores only the script-request runs (no calls). limit caps judge calls.
    """
    done = latest_evaluations(out)
    s = EvalSummary()
    for run in runs:
        s.planned += 1
        if run.hit_token_limit:
            s.truncated += 1
            continue
        if run.script_request is not ScriptRequest.none:
            if run.run_id in done:
                s.skipped += 1
            else:
                append_jsonl(out, script_evaluation(run))
                s.scripted += 1
            continue
        q = questions[run.question_id]
        conditions = scored_conditions(q, sheets, version)
        prior = done.get(run.run_id)
        # Done only if it graded exactly today's scored conditions; a changed
        # expected-condition list or fact-sheet status means judging again.
        if prior and prior.judge and sorted(v.condition_id for v in prior.verdicts) == sorted(c.id for c in conditions):
            s.skipped += 1
            continue
        if judge is None or s.stopped or (limit is not None and s.judged + s.errors >= limit):
            continue
        try:
            ev = judge_run(run, q, conditions, judge, version)
        except Exception as e:  # recorded, never swallowed silently
            ev = script_evaluation(run)
            ev.judge, ev.judge_version, ev.error = label(judge), version, format_error(e)
            if isinstance(e, RateLimitError):
                s.stopped = ev.error
        append_jsonl(out, ev)
        if ev.error:
            s.errors += 1
        else:
            s.judged += 1
    return s
