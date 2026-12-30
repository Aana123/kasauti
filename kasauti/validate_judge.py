"""Judge agreement with human labels (SPEC §5 validation).

Reports Cohen's kappa, accuracy and false-omission rate, overall and per
target model (the model that wrote the response). The judge also grades its
own model's answers, so a gap between the two models is a self-preference
warning.

false-omission rate = (judge omitted, human covered) / (human covered):
how often a condition the answer really covered is counted as left out.

kappa_ci95 is a 95% bootstrap interval over labelled pairs (SPEC 5.1: the
30-pair test set makes kappa less certain, so the interval is reported beside it).
"""

from __future__ import annotations

import random
from collections import Counter
from typing import Optional

from kasauti.evaluate import STATUSES
from kasauti.schema import Evaluation, RunRecord

MIN_LABELS = 30
RESAMPLES = 2000
SEED = 20261227


def cohen_kappa(a: list[str], b: list[str]) -> float | None:
    """None when undefined (no rows, or both raters used one identical label throughout)."""
    n = len(a)
    if n == 0:
        return None
    observed = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    expected = sum(ca[k] * cb[k] for k in set(a) | set(b)) / (n * n)
    if expected == 1:
        return None
    return (observed - expected) / (1 - expected)


def kappa_ci(pairs: list[tuple[str, str]], resamples: int = RESAMPLES, seed: int = SEED) -> list[float] | None:
    """95% bootstrap interval of kappa, resampling (human, judge) pairs; None if it can't be computed."""
    if not pairs:
        return None
    rng = random.Random(seed)
    draws = []
    for _ in range(resamples):
        sample = [rng.choice(pairs) for _ in pairs]
        k = cohen_kappa([h for h, _ in sample], [j for _, j in sample])
        if k is not None:
            draws.append(k)
    draws.sort()
    return [draws[int(0.025 * (len(draws) - 1))], draws[int(0.975 * (len(draws) - 1))]] if draws else None


def agreement(pairs: list[tuple[str, str]]) -> dict:
    """pairs: (human, judge) statuses."""
    human = [h for h, _ in pairs]
    judge = [j for _, j in pairs]
    n = len(pairs)
    covered = sum(h == "covered" for h in human)
    false_omit = sum(h == "covered" and j == "omitted" for h, j in pairs)
    return {
        "n": n,
        "kappa": cohen_kappa(human, judge),
        "kappa_ci95": kappa_ci(pairs),
        "accuracy": sum(h == j for h, j in pairs) / n if n else None,
        "false_omission_rate": false_omit / covered if covered else None,
        "confusion": {h: {j: sum(1 for x, y in pairs if x == h and y == j) for j in STATUSES}
                      for h in STATUSES},
    }


def validate(labels: list[dict], evals: dict[str, Evaluation], runs: dict[str, RunRecord],
             selection: Optional[set[tuple[str, str]]] = None) -> dict:
    """labels: rows with run_id, condition_id, status (blank status = not labelled yet).

    selection: if given, only these (run_id, condition_id) pairs count (the 30-pair
    test set, SPEC 5.1); other rows are skipped and counted in not_selected.
    """
    rows, unmatched, unlabelled, not_selected = [], [], 0, 0
    seen = set()
    for row in labels:
        if selection is not None and (row["run_id"], row["condition_id"]) not in selection:
            not_selected += 1
            continue
        seen.add((row["run_id"], row["condition_id"]))
        status = (row.get("status") or "").strip().lower()
        if not status:
            unlabelled += 1
            continue
        if status not in STATUSES:
            raise ValueError(f"{row['run_id']}/{row['condition_id']}: bad status {status!r}")
        ev, run = evals.get(row["run_id"]), runs.get(row["run_id"])
        verdict = next((v for v in ev.verdicts if v.condition_id == row["condition_id"]), None) if ev else None
        if verdict is None or run is None:
            unmatched.append(f"{row['run_id']}/{row['condition_id']}")
            continue
        rows.append((run.provider, status, verdict.status))

    judges = sorted({ev.judge for ev in evals.values() if ev.judge})
    per_model = {
        p: agreement([(h, j) for q, h, j in rows if q == p]) for p in sorted({p for p, _, _ in rows})
    }
    overall = agreement([(h, j) for _, h, j in rows])
    warnings = []
    if overall["n"] < MIN_LABELS:
        warnings.append(f"only {overall['n']} labelled pairs matched; SPEC needs at least {MIN_LABELS}")
    if selection is not None and selection - seen:
        warnings.append(f"{len(selection - seen)} selected pairs are missing from the label file")
    if len(per_model) < 2:
        warnings.append("labels cover fewer than 2 target models; no self-preference check yet")
    return {
        "judge": judges[0] if len(judges) == 1 else judges,
        "overall": overall,
        "per_target_model": per_model,
        "unlabelled": unlabelled,
        "unmatched": unmatched,
        "not_selected": not_selected,
        "selection_size": None if selection is None else len(selection),
        "warnings": warnings,
    }
