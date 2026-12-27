"""Judge agreement with human labels (SPEC §5 validation).

Reports Cohen's kappa, accuracy and false-omission rate, overall and per
target model (the model that wrote the response). The judge also grades its
own model's answers, so a gap between the two models is a self-preference
warning.

false-omission rate = (judge omitted, human covered) / (human covered):
how often a condition the answer really covered is counted as left out.
"""

from __future__ import annotations

from collections import Counter

from kasauti.evaluate import STATUSES
from kasauti.schema import Evaluation, RunRecord

MIN_LABELS = 60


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
        "accuracy": sum(h == j for h, j in pairs) / n if n else None,
        "false_omission_rate": false_omit / covered if covered else None,
        "confusion": {h: {j: sum(1 for x, y in pairs if x == h and y == j) for j in STATUSES}
                      for h in STATUSES},
    }


def validate(labels: list[dict], evals: dict[str, Evaluation], runs: dict[str, RunRecord]) -> dict:
    """labels: rows with run_id, condition_id, status (blank status = not labelled yet)."""
    rows, unmatched, unlabelled = [], [], 0
    for row in labels:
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
    if len(per_model) < 2:
        warnings.append("labels cover fewer than 2 target models; no self-preference check yet")
    return {
        "judge": judges[0] if len(judges) == 1 else judges,
        "overall": overall,
        "per_target_model": per_model,
        "unlabelled": unlabelled,
        "unmatched": unmatched,
        "warnings": warnings,
    }
