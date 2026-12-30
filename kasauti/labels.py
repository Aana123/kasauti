"""Sample (run, condition) pairs for human labelling (SPEC §5 validation).

Pairs are drawn at random from script_request=none runs and confirmed
conditions only (contested and unconfirmed ones have no single right answer), before any judge
prompt tuning, a fixed number per target model. Sampling is additive: run it
again later (e.g. once the Groq baseline is complete) and it tops up each
model to its quota without touching rows already in the file. The human copies
the file to its `labelled_path` (to_label.csv -> human_labels.csv) and fills
`status` (and optionally `evidence`) there. A file with any filled `status` is
never rewritten.

The test set (SPEC 5.1) is drawn into its own file with `exclude` set to the
development set's pairs, so no (run, condition) pair is in both. Pairs v2 doesn't
grade (a null key point for that question) are never drawn.

The final test set is a fixed subset of that file (SPEC 5.1, 31 Dec): per target
model, the TEST_PER_MODEL pairs with the lowest sha256("run_id:condition_id").
It uses no answer content and no judge result.
"""

from __future__ import annotations

import csv
import hashlib
import random
from pathlib import Path
from typing import Iterable, Optional

from kasauti.evaluate import expected_conditions
from kasauti.schema import CanonicalQuestion, ConditionStatus, RunRecord, SchemeFactSheet, ScriptRequest

COLUMNS = [
    "run_id", "condition_id", "status", "evidence", "notes",
    "question_id", "variant_kind", "severity", "key_point", "condition_statement", "question_en", "prompt",
    "response",
]
PER_MODEL = 30
SEED = 20261227
TEST_PER_MODEL = 15


class LabelledFileError(Exception):
    """`out` already holds human labels; sampling never rewrites a labelled file."""


def labelled_path(out: Path) -> Path:
    """Where the human saves the labelled copy: to_label.csv -> human_labels.csv,
    test_to_label.csv -> human_test_labels.csv."""
    stem = out.stem.replace("to_label", "labels") if "to_label" in out.stem else out.stem
    return out.with_name(f"human_{stem}{out.suffix}")


def read_label_rows(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def sample_labels(
    runs: Iterable[RunRecord],
    questions: dict[str, CanonicalQuestion],
    sheets: dict[str, SchemeFactSheet],
    out: Path,
    per_model: int = PER_MODEL,
    providers: Optional[set[str]] = None,
    seed: int = SEED,
    exclude: Iterable[tuple[str, str]] = (),
) -> dict[str, int]:
    """Top up each provider in `providers` (default: all present) to per_model rows.

    Returns {provider: rows added}. The provider column is left out of the
    file so the labeller doesn't know which model wrote the response.
    Raises LabelledFileError, before writing anything, if `out` has any filled `status`.
    """
    existing = read_label_rows(out)
    labelled = sum(1 for row in existing if (row.get("status") or "").strip())
    if labelled:
        raise LabelledFileError(f"{out} already has {labelled} labelled rows; refusing to overwrite it")
    runs = [r for r in runs if r.script_request is ScriptRequest.none and r.response.strip()
            and not r.hit_token_limit]
    by_id = {r.run_id: r for r in runs}
    taken = {(row["run_id"], row["condition_id"]) for row in existing} | set(exclude)
    have: dict[str, int] = {}
    for row in existing:
        if row["run_id"] in by_id:
            p = by_id[row["run_id"]].provider
            have[p] = have.get(p, 0) + 1

    rng = random.Random(seed)
    added: dict[str, int] = {}
    new_rows = []
    for provider in sorted({r.provider for r in runs}):
        if providers is not None and provider not in providers:
            continue
        pairs = []
        for r in runs:
            if r.provider != provider:
                continue
            q = questions[r.question_id]
            pairs += [(r, c) for c in expected_conditions(q, sheets)
                      if c.status is ConditionStatus.confirmed and c.graded(q.id, "v2")
                      and (r.run_id, c.id) not in taken]
        pairs.sort(key=lambda rc: (rc[0].run_id, rc[1].id))  # file order never changes the sample
        need = max(0, per_model - have.get(provider, 0))
        chosen = rng.sample(pairs, min(need, len(pairs)))
        added[provider] = len(chosen)
        for r, c in chosen:
            q = questions[r.question_id]
            new_rows.append({
                "run_id": r.run_id, "condition_id": c.id, "status": "", "evidence": "", "notes": "",
                "question_id": r.question_id, "variant_kind": r.variant_kind.value,
                "severity": c.severity.value, "key_point": c.key_point_for(q.id) or "",
                "condition_statement": c.statement,
                "question_en": q.text_en, "prompt": r.prompt, "response": r.response,
            })
    rng.shuffle(new_rows)  # interleave models so the labeller can't infer them from position
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(existing + new_rows)
    return added


def pair_hash(run_id: str, condition_id: str) -> str:
    return hashlib.sha256(f"{run_id}:{condition_id}".encode()).hexdigest()


def select_test_pairs(rows: Iterable[dict], runs: dict[str, RunRecord],
                      per_model: int = TEST_PER_MODEL) -> list[tuple[str, str]]:
    """Per target model, the per_model pairs with the lowest pair_hash; sorted output."""
    by_model: dict[str, list[tuple[str, str]]] = {}
    for row in rows:
        run = runs.get(row["run_id"])
        if run is None:
            raise ValueError(f"{row['run_id']}: not in the runs file")
        by_model.setdefault(run.provider, []).append((row["run_id"], row["condition_id"]))
    chosen = []
    for pairs in by_model.values():
        chosen += sorted(set(pairs), key=lambda rc: pair_hash(*rc))[:per_model]
    return sorted(chosen)


def selection_digest(pairs: Iterable[tuple[str, str]]) -> str:
    """sha256 of the sorted "run_id,condition_id" lines, each ending in a newline, no header."""
    return hashlib.sha256("".join(sorted(f"{r},{c}\n" for r, c in pairs)).encode()).hexdigest()


def write_selection(pairs: Iterable[tuple[str, str]], path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["run_id", "condition_id"])
        w.writerows(sorted(pairs))


def read_selection(path: Path) -> set[tuple[str, str]]:
    return {(row["run_id"], row["condition_id"]) for row in read_label_rows(path)}
