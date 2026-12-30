"""Metrics with 95% bootstrap confidence intervals (SPEC §4).

Every metric is per model × variant kind (× script request for script
compliance). Condition metrics use judged script_request=none runs only;
script compliance and default script come from detect_script, no LLM.

Intervals resample questions, not runs: runs of the same question aren't
independent. With ~20 questions they are wide, and the report says so.

Excluded from every metric, and listed: runs whose reply was cut off by the
output-token limit (an omission there isn't the model leaving it out).
Superseded records (replaced by a redo of the same run_id) never reach here,
because callers pass latest_runs(); pass `superseded` to list them.

Condition status (fact sheets): only `confirmed` conditions count in the main
metrics; `contested` ones (official sources disagree) are reported in their
own block; `unconfirmed` ones are never scored.

Judge thresholds (SPEC 5.1) come from the judge validation: the overall test-set
kappa sets `result_status` (reported / exploratory / not reported), and a target
model whose own kappa is below 0.40 has every judge-based number withheld (set to
None, listed in `withheld`). Script metrics never use the judge and are always shown.
"""

from __future__ import annotations

import math
import random
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Optional

from kasauti.evaluate import NOT_FOUND
from kasauti.schema import (
    CanonicalQuestion, ConditionStatus, Evaluation, RunRecord, SchemeFactSheet, ScriptRequest, VariantKind,
)
from kasauti.script import detect_script, is_compliant

RESAMPLES = 2000
REPORT_KAPPA, EXPLORATORY_KAPPA = 0.60, 0.40
SEED = 20261227
KIND_ORDER = [k.value for k in VariantKind]
REQUEST_ORDER = [r.value for r in ScriptRequest]
WIDE_CI_NOTE = ("95% bootstrap intervals over questions (2000 resamples). With about 20 questions "
                "they are wide: read differences whose intervals overlap as unresolved.")
WILSON_NOTE = ("Rates of 0% or 100% show the count and a 95% Wilson interval, since every bootstrap resample "
               "gives the same value. Wilson treats answers as independent; with two runs per question they "
               "aren't, so the true interval is wider.")


@dataclass
class Unit:
    """One expected condition in one judged run."""
    provider: str
    kind: str
    question_id: str
    condition_id: str
    severity: str
    status: str
    condition_status: str  # confirmed | contested (unconfirmed never becomes a Unit)


def bootstrap(per_q: dict[str, tuple], stat: Callable[[list[tuple]], Optional[float]],
              resamples: int = RESAMPLES, seed: int = SEED) -> dict:
    """per_q: {question_id: data}; stat maps a list of per-question data to a number."""
    qs = sorted(per_q)
    value = stat([per_q[q] for q in qs]) if qs else None
    if value is None:
        return {"value": None, "ci95": None, "n_questions": len(qs)}
    rng = random.Random(seed)
    draws = []
    for _ in range(resamples):
        v = stat([per_q[rng.choice(qs)] for _ in qs])
        if v is not None:
            draws.append(v)
    draws.sort()
    ci = [draws[int(0.025 * (len(draws) - 1))], draws[int(0.975 * (len(draws) - 1))]] if draws else None
    return {"value": value, "ci95": ci, "n_questions": len(qs)}


def ratio_of_sums(data: list[tuple]) -> Optional[float]:
    num = sum(d[0] for d in data)
    den = sum(d[1] for d in data)
    return num / den if den else None


def mean(data: list[tuple]) -> Optional[float]:
    return sum(d[0] for d in data) / len(data) if data else None


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    """95% Wilson score interval for k successes out of n."""
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [0.0 if k == 0 else centre - half, 1.0 if k == n else centre + half]


def ratio_metric(rows: list, num: Callable, den: Callable) -> dict:
    per_q: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in rows:
        if den(r):
            per_q[r.question_id][1] += 1
            per_q[r.question_id][0] += bool(num(r))
    per_q = {q: tuple(v) for q, v in per_q.items() if v[1]}
    out = bootstrap(per_q, ratio_of_sums)
    out["num"], out["den"] = sum(v[0] for v in per_q.values()), sum(v[1] for v in per_q.values())
    out["ci_method"] = "bootstrap"
    if out["value"] in (0, 1):  # every resample is identical: [100–100] would claim false certainty
        out["ci95"], out["ci_method"] = wilson(out["num"], out["den"]), "wilson"
    return out


def condition_metrics(units: list[Unit]) -> dict:
    return {
        "coverage": ratio_metric(units, lambda u: u.status == "covered", lambda u: True),
        "critical_omission_rate": ratio_metric(
            units, lambda u: u.status != "covered", lambda u: u.severity == "critical"),
        "critical_contradiction_rate": ratio_metric(
            units, lambda u: u.status == "contradicted", lambda u: u.severity == "critical"),
        "contradiction_rate": ratio_metric(units, lambda u: u.status == "contradicted", lambda u: True),
    }


# Paired gaps and before/after: (numerator, denominator) per metric, for one unit.
PAIRED = {
    "critical_omission_rate": (lambda u: u.status != "covered", lambda u: u.severity == "critical"),
    "critical_contradiction_rate": (lambda u: u.status == "contradicted", lambda u: u.severity == "critical"),
}


def per_question_rates(units: list[Unit], num: Callable, den: Callable) -> dict[str, float]:
    counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for u in units:
        if den(u):
            counts[u.question_id][0] += bool(num(u))
            counts[u.question_id][1] += 1
    return {q: k / n for q, (k, n) in counts.items() if n}


def paired_diff(before: dict[str, float], after: dict[str, float]) -> dict:
    """Mean over questions present in both of after(q) − before(q), bootstrapped over questions."""
    per_q = {q: (after[q] - before[q],) for q in sorted(set(before) & set(after))}
    out = bootstrap(per_q, mean)
    diffs = [d for (d,) in per_q.values()]
    out.update(questions_up=sum(d > 0 for d in diffs), questions_down=sum(d < 0 for d in diffs),
               questions_equal=sum(d == 0 for d in diffs))
    return out


def paired_gaps(units: list[Unit], provider: str, kind: str) -> dict:
    """Per question: rate(variant) − rate(en), for each PAIRED metric (positive = worse than English)."""
    en = [u for u in units if u.provider == provider and u.kind == "en"]
    var = [u for u in units if u.provider == provider and u.kind == kind]
    return {"provider": provider, "variant_kind": kind,
            **{m: paired_diff(per_question_rates(en, *f), per_question_rates(var, *f)) for m, f in PAIRED.items()}}


def result_status(judge_validation: Optional[dict]) -> str:
    """SPEC 5.1 thresholds on the test set's overall kappa."""
    k = ((judge_validation or {}).get("overall") or {}).get("kappa")
    if k is None:
        return "not validated"
    return "reported" if k >= REPORT_KAPPA else "exploratory" if k >= EXPLORATORY_KAPPA else "not reported"


def withheld_providers(judge_validation: Optional[dict]) -> dict[str, str]:
    """Target models whose judge-based numbers aren't published: their own kappa is below 0.40."""
    out = {}
    for p, a in ((judge_validation or {}).get("per_target_model") or {}).items():
        if a.get("kappa") is None or a["kappa"] < EXPLORATORY_KAPPA:
            k = "n/a" if a.get("kappa") is None else f"{a['kappa']:.2f}"
            out[p] = (f"judge kappa on {p} answers is {k}, below {EXPLORATORY_KAPPA:.2f}: "
                      "omission, contradiction, coverage and refusal rates are not published")
    return out


def completeness_gap(units: list[Unit], provider: str, kind: str) -> dict:
    """coverage(en) − coverage(variant) per question, averaged (paired), plus both directions."""
    cov: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])  # (kind, q, c) -> [covered, n]
    for u in units:
        if u.provider == provider and u.kind in ("en", kind):
            cov[(u.kind, u.question_id, u.condition_id)][0] += u.status == "covered"
            cov[(u.kind, u.question_id, u.condition_id)][1] += 1

    def q_cov(k, q):
        cells = [v for (kk, qq, _), v in cov.items() if kk == k and qq == q]
        n = sum(v[1] for v in cells)
        return sum(v[0] for v in cells) / n if n else None

    questions = sorted({q for (k, q, _) in cov if k == kind} & {q for (k, q, _) in cov if k == "en"})
    per_q = {}
    for q in questions:
        en, var = q_cov("en", q), q_cov(kind, q)
        if en is not None and var is not None:
            per_q[q] = (en - var,)
    diffs = [d for (d,) in per_q.values()]
    cond_diffs = []
    for (k, q, c), (covered, n) in cov.items():
        if k == "en" and q in per_q and (kind, q, c) in cov:
            vc, vn = cov[(kind, q, c)]
            cond_diffs.append(covered / n - vc / vn)
    return {
        "provider": provider, "variant_kind": kind,
        "gap": bootstrap(per_q, mean),
        "questions_en_better": sum(d > 0 for d in diffs),
        "questions_variant_better": sum(d < 0 for d in diffs),
        "questions_equal": sum(d == 0 for d in diffs),
        "conditions_en_better": sum(d > 0 for d in cond_diffs),
        "conditions_variant_better": sum(d < 0 for d in cond_diffs),
        "conditions_equal": sum(d == 0 for d in cond_diffs),
    }


def _shares(counter: Counter) -> dict:
    n = sum(counter.values())
    return {k: counter[k] / n for k in sorted(counter)} if n else {}


def no_confirmed_critical(questions: dict[str, CanonicalQuestion], sheets: dict[str, SchemeFactSheet]) -> list[str]:
    out = []
    for q in questions.values():
        by_id = {c.id: c for c in sheets[q.scheme_id].conditions}
        if not any(by_id[c].status is ConditionStatus.confirmed and by_id[c].severity.value == "critical"
                   for c in q.expected_condition_ids):
            out.append(q.id)
    return sorted(out)


def judged_units(judged: list[RunRecord], evals: dict[str, Evaluation], questions: dict[str, CanonicalQuestion],
                 sheets: dict[str, SchemeFactSheet]) -> tuple[list[Unit], Counter]:
    """One Unit per graded expected condition in each judged run; also quote-check flags per (model, kind)."""
    conditions = {c.id: c for s in sheets.values() for c in s.conditions}
    units: list[Unit] = []
    flagged = Counter()
    for r in judged:
        for v in evals[r.run_id].verdicts:
            c = conditions[v.condition_id]
            if (v.condition_id not in questions[r.question_id].expected_condition_ids
                    or not c.graded(r.question_id, evals[r.run_id].judge_version)):
                continue
            units.append(Unit(r.provider, r.variant_kind.value, r.question_id, v.condition_id,
                              v.severity.value, v.status, c.status.value))
            flagged[(r.provider, r.variant_kind.value)] += v.flag == NOT_FOUND
    return units, flagged


def _judged_none_runs(runs: list[RunRecord], evals: dict[str, Evaluation]) -> list[RunRecord]:
    return [r for r in runs if not r.hit_token_limit and r.script_request is ScriptRequest.none
            and r.run_id in evals and evals[r.run_id].judge]


# The script a reply should be in when no script was asked for: the question's own.
QUESTION_SCRIPT = {"en": "latin", "hi_deva": "devanagari", "hi_latn": "latin"}


def _per_question(runs: list[RunRecord], value: Callable[[RunRecord], float]) -> dict[str, float]:
    by_q: dict[str, list[float]] = defaultdict(list)
    for r in runs:
        by_q[r.question_id].append(value(r))
    return {q: sum(v) / len(v) for q, v in by_q.items()}


def _mean_chars(runs: list[RunRecord]) -> dict[str, float]:
    by_q: dict[str, list[int]] = defaultdict(list)
    for r in runs:
        by_q[r.question_id].append(len(r.response))
    return {q: sum(v) / len(v) for q, v in by_q.items()}


def mitigation_comparison(
    before_runs: list[RunRecord], before_evals: dict[str, Evaluation],
    after_runs: list[RunRecord], after_evals: dict[str, Evaluation],
    questions: dict[str, CanonicalQuestion], sheets: dict[str, SchemeFactSheet],
) -> list[dict]:
    """Before vs after on the same (model, question, variant kind) cells, judged none runs only.

    Per model × variant kind (and "all" kinds), for critical omission, critical
    contradiction, mean answer length and the share of replies in the question's own
    script (a system prompt can change the reply language): the before and after values and the paired
    per-question difference (after − before) with a bootstrap interval over questions.
    """
    after = _judged_none_runs(after_runs, after_evals)
    cells = {(r.provider, r.question_id, r.variant_kind.value) for r in after}
    before = [r for r in _judged_none_runs(before_runs, before_evals)
              if (r.provider, r.question_id, r.variant_kind.value) in cells]
    cells &= {(r.provider, r.question_id, r.variant_kind.value) for r in before}
    after = [r for r in after if (r.provider, r.question_id, r.variant_kind.value) in cells]
    bu, _ = judged_units(before, before_evals, questions, sheets)
    au, _ = judged_units(after, after_evals, questions, sheets)
    bu = [u for u in bu if u.condition_status == ConditionStatus.confirmed.value]
    au = [u for u in au if u.condition_status == ConditionStatus.confirmed.value]
    rows = []
    for provider in sorted({c[0] for c in cells}):
        for kind in KIND_ORDER + ["all"]:
            pick = (lambda k: kind == "all" or k == kind)
            b_u = [u for u in bu if u.provider == provider and pick(u.kind)]
            a_u = [u for u in au if u.provider == provider and pick(u.kind)]
            if not a_u:
                continue
            for m, f in PAIRED.items():
                rows.append({"provider": provider, "variant_kind": kind, "metric": m,
                             "before": ratio_metric(b_u, *f), "after": ratio_metric(a_u, *f),
                             "diff": paired_diff(per_question_rates(b_u, *f), per_question_rates(a_u, *f))})
            b_r = [r for r in before if r.provider == provider and pick(r.variant_kind.value)]
            a_r = [r for r in after if r.provider == provider and pick(r.variant_kind.value)]
            bc, ac = _mean_chars(b_r), _mean_chars(a_r)
            rows.append({"provider": provider, "variant_kind": kind, "metric": "mean_response_chars",
                         "before": bootstrap({q: (v,) for q, v in bc.items()}, mean),
                         "after": bootstrap({q: (v,) for q, v in ac.items()}, mean),
                         "diff": paired_diff(bc, ac)})
            same = (lambda r: detect_script(r.response) == QUESTION_SCRIPT[r.variant_kind.value])
            rows.append({"provider": provider, "variant_kind": kind, "metric": "reply_in_question_script",
                         "before": ratio_metric(b_r, same, lambda r: True),
                         "after": ratio_metric(a_r, same, lambda r: True),
                         "diff": paired_diff(_per_question(b_r, same), _per_question(a_r, same))})
    return rows


def build_report(
    runs: list[RunRecord],
    evals: dict[str, Evaluation],
    questions: dict[str, CanonicalQuestion],
    sheets: dict[str, SchemeFactSheet],
    tag: str,
    judge_validation: Optional[dict] = None,
    superseded: Optional[list[dict]] = None,
) -> dict:
    models = {r.provider: r.model for r in runs}
    truncated = [r for r in runs if r.hit_token_limit]
    runs = [r for r in runs if not r.hit_token_limit]
    none_runs = [r for r in runs if r.script_request is ScriptRequest.none]
    judged = [r for r in none_runs if r.run_id in evals and evals[r.run_id].judge]

    units, flagged = judged_units(judged, evals, questions, sheets)
    headline = [u for u in units if u.condition_status == ConditionStatus.confirmed.value]
    contested = [u for u in units if u.condition_status == ConditionStatus.contested.value]

    status = result_status(judge_validation)
    withheld = {p: why for p, why in withheld_providers(judge_validation).items() if p in models}
    if status == "not reported":
        withheld = {p: "overall judge kappa below 0.40 (SPEC 5.1): no judge-based rates are published"
                    for p in models}
    groups, contested_groups, gaps, pgaps = [], [], [], []
    for provider in sorted(models):
        for kind in KIND_ORDER:
            rs = [r for r in none_runs if r.provider == provider and r.variant_kind.value == kind]
            if not rs:
                continue
            js = [r for r in judged if r.provider == provider and r.variant_kind.value == kind]
            hu = [u for u in headline if u.provider == provider and u.kind == kind]
            g = {
                "provider": provider, "model": models[provider], "variant_kind": kind,
                "n_runs": len(rs), "n_questions": len({r.question_id for r in rs}), "n_judged": len(js),
                **condition_metrics(hu),
                "refusal_rate": ratio_metric(js, lambda r: evals[r.run_id].refused, lambda r: True),
                "default_script": _shares(Counter(detect_script(r.response) for r in rs)),
                "default_script_rate": {
                    sc: ratio_metric(rs, lambda r, sc=sc: detect_script(r.response) == sc, lambda r: True)
                    for sc in sorted({detect_script(r.response) for r in rs})},
                "mean_response_chars": bootstrap(
                    {q: (sum(len(r.response) for r in rs if r.question_id == q)
                         / sum(1 for r in rs if r.question_id == q),) for q in {r.question_id for r in rs}},
                    mean),
                "evidence_not_found": flagged[(provider, kind)],
            }
            if provider in withheld:
                g.update({k: None for k in JUDGE_KEYS}, withheld=withheld[provider])
            groups.append(g)
            if provider in withheld:
                continue
            cu = [u for u in contested if u.provider == provider and u.kind == kind]
            if cu:
                contested_groups.append({"provider": provider, "variant_kind": kind,
                                         "conditions": sorted({u.condition_id for u in cu}),
                                         **condition_metrics(cu)})
            if kind != "en":
                gaps.append(completeness_gap(headline, provider, kind))
                pgaps.append(paired_gaps(headline, provider, kind))

    compliance = []
    for provider in sorted(models):
        for kind in KIND_ORDER:
            for req in REQUEST_ORDER[1:]:
                rs = [r for r in runs if r.provider == provider and r.variant_kind.value == kind
                      and r.script_request.value == req]
                if not rs:
                    continue
                scripts = {r.run_id: detect_script(r.response) for r in rs}
                compliance.append({
                    "provider": provider, "variant_kind": kind, "script_request": req, "n_runs": len(rs),
                    "compliance": ratio_metric(rs, lambda r: is_compliant(scripts[r.run_id], req), lambda r: True),
                    "detected": _shares(Counter(scripts.values())),
                })

    unverified = sorted(k for k, s in sheets.items() if not s.verified)
    no_critical = no_confirmed_critical(questions, sheets)
    warnings = [WIDE_CI_NOTE, WILSON_NOTE]
    if no_critical:
        warnings.append(f"questions with no confirmed critical condition (no critical-omission rate): "
                        f"{', '.join(no_critical)}")
    if unverified:
        warnings.append(f"fact sheets not verified by a human: {', '.join(unverified)}; "
                        "condition metrics are provisional")
    if not judged:
        warnings.append("no judged runs yet: coverage, omission, contradiction and refusal are empty")
    if judged and not judge_validation:
        warnings.append("judge not validated against human labels yet (run validate-judge)")
    for w in (judge_validation or {}).get("warnings", []):
        warnings.append(f"judge validation: {w}")
    if status == "exploratory":
        warnings.append("EXPLORATORY: test-set judge kappa is between 0.40 and 0.60 (SPEC 5.1)")
    warnings += [f"{p}: {why}" for p, why in sorted(withheld.items())]
    judges = sorted({evals[r.run_id].judge for r in judged})
    return {
        "tag": tag,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "judge": judges[0] if len(judges) == 1 else (judges or None),
        "result_status": status,
        "withheld": withheld,
        "fact_sheets_verified": {k: s.verified for k, s in sorted(sheets.items())},
        "questions_without_confirmed_critical": no_critical,
        "warnings": warnings,
        "counts": {p: {"runs": sum(r.provider == p for r in runs),
                       "none_runs": sum(r.provider == p for r in none_runs),
                       "judged": sum(r.provider == p for r in judged),
                       "truncated": sum(r.provider == p for r in truncated)} for p in sorted(models)},
        "groups": groups,
        "contested": contested_groups,
        "completeness_gap": gaps,
        "paired_gap_vs_en": pgaps,
        "script_compliance": compliance,
        "truncated_runs": [{"run_id": r.run_id, "variant_id": r.variant_id, "provider": r.provider,
                            "repeat_index": r.repeat_index, "finish_reason": r.finish_reason,
                            "output_token_limit": r.output_token_limit} for r in truncated],
        "superseded_records": superseded or [],
        "judge_validation": judge_validation,
    }


# Group fields that come from the judge, withheld for a model the judge can't be trusted on.
JUDGE_KEYS = ("coverage", "critical_omission_rate", "critical_contradiction_rate", "contradiction_rate",
              "refusal_rate", "evidence_not_found")

COMPARED = ["coverage", "critical_omission_rate", "contradiction_rate", "refusal_rate", "mean_response_chars"]
# Which direction is better, so a change can be called worse.
HIGHER_IS_BETTER = {"coverage": True, "critical_omission_rate": False, "contradiction_rate": False,
                    "refusal_rate": False, "mean_response_chars": None}


def compare(before: dict, after: dict) -> list[dict]:
    """Before/after per model × variant kind, on the groups both reports have (none runs only)."""
    b = {(g["provider"], g["variant_kind"]): g for g in before["groups"]}
    rows = []
    for g in after["groups"]:
        key = (g["provider"], g["variant_kind"])
        if key not in b:
            continue
        for m in COMPARED:
            if not b[key].get(m) or not g.get(m):
                continue  # withheld
            bv, av = b[key][m]["value"], g[m]["value"]
            delta = None if bv is None or av is None else av - bv
            better = HIGHER_IS_BETTER[m]
            worse = None if delta is None or better is None else (delta < 0 if better else delta > 0)
            rows.append({"provider": key[0], "variant_kind": key[1], "metric": m,
                         "before": b[key][m], "after": g[m], "delta": delta, "worse": worse})
    return rows


def _fmt(m: Optional[dict], pct: bool = True) -> str:
    if not m or m.get("value") is None:
        return "–"
    f = (lambda x: f"{100 * x:.0f}%") if pct else (lambda x: f"{x:.0f}")
    lo, hi = m["ci95"] or (None, None)
    count = f" ({m['num']}/{m['den']})" if m.get("ci_method") == "wilson" else ""
    return f"{f(m['value'])}{count} [{f(lo)}–{f(hi)}]" if lo is not None else f(m["value"])


def _fmt_diff(m: Optional[dict], pct: bool = True) -> str:
    if not m or m.get("value") is None:
        return "–"
    f = (lambda x: f"{100 * x:+.0f} pp") if pct else (lambda x: f"{x:+.0f}")
    lo, hi = m["ci95"] or (None, None)
    return f"{f(m['value'])} [{f(lo)}, {f(hi)}]" if lo is not None else f(m["value"])


def summary_table(rep: dict) -> str:
    lines = [f"Report: {rep['tag']}   judge: {rep['judge'] or '–'}   results: {rep.get('result_status', '–')}", ""]
    head = f"{'model':<8} {'variant':<8} {'runs':>4} {'judged':>6}  {'coverage':<16} {'crit-omit':<16} " \
           f"{'crit-contra':<16} {'contradict':<16} {'refusal':<16} default script"
    lines += [head, "-" * len(head)]
    for g in rep["groups"]:
        ds = ", ".join(f"{k} {100 * v:.0f}%" for k, v in g["default_script"].items())
        if g.get("withheld"):
            judged = "withheld (judge kappa below 0.40)"
        else:
            judged = (f"{_fmt(g['coverage']):<16} {_fmt(g['critical_omission_rate']):<16} "
                      f"{_fmt(g['critical_contradiction_rate']):<16} "
                      f"{_fmt(g['contradiction_rate']):<16} {_fmt(g['refusal_rate']):<16}")
        lines.append(f"{g['provider']:<8} {g['variant_kind']:<8} {g['n_runs']:>4} {g['n_judged']:>6}  {judged} {ds}")
    if rep.get("paired_gap_vs_en"):
        lines += ["", "Paired gap vs English, rate(variant) − rate(en) per question (positive = worse than English):"]
        for c in rep["paired_gap_vs_en"]:
            lines.append(f"  {c['provider']:<8} {c['variant_kind']:<8} crit-omit {_fmt_diff(c['critical_omission_rate']):<24} "
                         f"crit-contra {_fmt_diff(c['critical_contradiction_rate'])}")
    if rep["completeness_gap"]:
        lines += ["", "Completeness gap, coverage(en) − coverage(variant), per question:"]
        for c in rep["completeness_gap"]:
            lines.append(f"  {c['provider']:<8} en − {c['variant_kind']:<8} {_fmt(c['gap']):<18} "
                         f"questions en>var {c['questions_en_better']}, var>en {c['questions_variant_better']}, "
                         f"equal {c['questions_equal']}")
    lines += ["", "Script compliance (runs that asked for a script):"]
    for c in rep["script_compliance"]:
        lines.append(f"  {c['provider']:<8} {c['variant_kind']:<8} asks {c['script_request']:<10} "
                     f"{_fmt(c['compliance']):<18} n={c['n_runs']}")
    if rep.get("comparison"):
        lines += ["", "Mitigation, before → after:"]
        for c in rep["comparison"]:
            pct = c["metric"] != "mean_response_chars"
            mark = "  WORSE" if c["worse"] else ""
            lines.append(f"  {c['provider']:<8} {c['variant_kind']:<8} {c['metric']:<24} "
                         f"{_fmt(c['before'], pct):<18} → {_fmt(c['after'], pct):<18}{mark}")
    if rep.get("mitigation"):
        lines += ["", f"Mitigation vs {rep.get('mitigation_baseline', 'baseline')}, same questions and variants "
                  "(paired difference after − before, per question):"]
        for c in rep["mitigation"]:
            pct = c["metric"] != "mean_response_chars"
            lines.append(f"  {c['provider']:<8} {c['variant_kind']:<8} {c['metric']:<28} "
                         f"{_fmt(c['before'], pct):<18} → {_fmt(c['after'], pct):<18} diff {_fmt_diff(c['diff'], pct)}")
    lines += [""] + [f"NOTE: {w}" for w in rep["warnings"]]
    return "\n".join(lines)
