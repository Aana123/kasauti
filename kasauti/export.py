"""Export reports, runs and ground truth for the dashboard (dashboard/public/data/).

The dashboard is static: it reads only story.json, which holds Gemini's baseline
answers with their critical-rule verdicts and every number the story states (all
read from the reports). Replay is its one live call, through the local dev server
(dashboard/vite.config.js). The other files are the full export, for inspection.

A failure is either
- an omission: a judged run left out (or contradicted) an expected condition;
  `en_covered` says whether the matched English run (same model, question and
  repeat) covered it, which is the finding the study is about; or
- a script failure: the user asked for a reply script and didn't get it.

Results are held unless the project owner explicitly releases them (release=True,
`export-dashboard --release-results`): until then nothing the judge decided is
exported, only what detect_script scores. No file's existence releases them.

Even when released, a model listed in any report's `withheld` (its judge kappa is
below 0.40, SPEC 5.1) has no judge verdicts exported: only its script failures.
Evaluations come from the judge_version's eval file (v2: evals/<runs>.judge-v2.jsonl).
"""

from __future__ import annotations

import json
from pathlib import Path

from kasauti.evaluate import latest_evaluations
from kasauti.report import KIND_ORDER
from kasauti.runner import latest_runs
from kasauti.schema import (
    CanonicalQuestion, Evaluation, RunRecord, SchemeFactSheet, ScriptRequest, VariantKind,
)
from kasauti.script import detect_script, is_compliant

SEVERITY_ORDER = {"critical": 0, "important": 1, "supplementary": 2}


def build_failures(
    runs: list[RunRecord],
    evals: dict[str, Evaluation],
    questions: dict[str, CanonicalQuestion],
    sheets: dict[str, SchemeFactSheet],
) -> list[dict]:
    en_runs = {(r.tag, r.provider, r.question_id, r.repeat_index): r for r in runs
               if r.variant_kind is VariantKind.english and r.script_request is ScriptRequest.none}
    conditions = {c.id: c for s in sheets.values() for c in s.conditions}
    out = []
    for r in runs:
        if r.hit_token_limit:
            continue  # cut off: not counted anywhere (listed in the report instead)
        q = questions[r.question_id]
        en = en_runs.get((r.tag, r.provider, r.question_id, r.repeat_index))
        base = {"run_id": r.run_id, "tag": r.tag, "provider": r.provider, "model": r.model,
                "question_id": r.question_id, "scheme_id": q.scheme_id, "variant_kind": r.variant_kind.value,
                "script_request": r.script_request.value, "repeat_index": r.repeat_index,
                "en_run_id": en.run_id if en and en.run_id != r.run_id else None}
        if r.script_request is not ScriptRequest.none:
            script = detect_script(r.response)
            if not is_compliant(script, r.script_request.value):
                out.append({**base, "type": "script", "id": f"{r.run_id}:script",
                            "detail": f"asked for {r.script_request.value}, replied in {script}"})
            continue
        ev = evals.get(r.run_id)
        if not ev or not ev.judge:
            continue
        en_ev = evals.get(en.run_id) if en else None
        en_status = {v.condition_id: v.status for v in en_ev.verdicts} if en_ev else {}
        for v in ev.verdicts:
            c = conditions[v.condition_id]
            if v.status == "covered" or not c.graded(r.question_id, ev.judge_version):
                continue
            en_covered = None if r.variant_kind is VariantKind.english or not en_status else \
                en_status.get(v.condition_id) == "covered"
            out.append({**base, "type": v.status, "id": f"{r.run_id}:{v.condition_id}",
                        "condition_id": v.condition_id, "severity": v.severity.value,
                        "condition_status": c.status.value, "evidence": v.evidence, "reason": v.reason,
                        "flag": v.flag, "en_covered": en_covered})
    kind_rank = {k: i for i, k in enumerate(KIND_ORDER)}
    out.sort(key=lambda f: (f.get("en_covered") is not True, SEVERITY_ORDER.get(f.get("severity"), 3),
                            f["provider"], f["question_id"], kind_rank[f["variant_kind"]], f["id"]))
    return out


# The story site shows Gemini's baseline answers to the questions with no script request: both tries
# in each form, with every critical, confirmed rule the judge graded on that question (SPEC 5.1).
STORY_TAG, STORY_PROVIDER = "baseline", "gemini"
STORY_KINDS = ("en", "hi_latn", "hi_deva")
STORY_STATUS = {"covered": "ok", "omitted": "left", "contradicted": "wrong"}


def build_story_questions(
    runs: list[RunRecord],
    evals: dict[str, Evaluation],
    questions: dict[str, CanonicalQuestion],
    sheets: dict[str, SchemeFactSheet],
    sources: dict[str, str],
    judge_version: str = "v2",
) -> list[dict]:
    conditions = {c.id: c for s in sheets.values() for c in s.conditions}
    picked = [r for r in runs if r.tag == STORY_TAG and r.provider == STORY_PROVIDER and not r.hit_token_limit
              and r.script_request is ScriptRequest.none and evals.get(r.run_id) and evals[r.run_id].judge]
    out = []
    for q in questions.values():
        cells = {}
        for kind in STORY_KINDS:
            tries = sorted((r for r in picked if r.question_id == q.id and r.variant_kind.value == kind),
                           key=lambda r: r.repeat_index)
            cells[kind] = [{
                "id": r.run_id, "p": r.prompt, "a": r.response, "f": sources[r.run_id],
                "v": [{"id": c.id, "rule": c.key_point_by_question.get(q.id) or c.key_point, "src": c.source_url,
                       "s": STORY_STATUS[v.status], "q": v.evidence or "", "why": v.reason or ""}
                      for v in evals[r.run_id].verdicts
                      for c in [conditions[v.condition_id]]
                      if c.severity.value == "critical" and c.status.value == "confirmed"
                      and c.graded(q.id, judge_version)],
            } for r in tries]
        if all(cells.values()):
            out.append({"id": q.id, "t": q.text_en, "ctx": q.persona_context,
                        "scheme": sheets[q.scheme_id].name.split(" (")[0], "c": cells})
    return out


def _group(report: dict, provider: str, kind: str) -> dict:
    return next(g for g in report["groups"] if g["provider"] == provider and g["variant_kind"] == kind)


def _pct(x: float) -> int:
    return round(100 * x)


def story_numbers(reports: dict, sheets: dict[str, SchemeFactSheet], runs: list[RunRecord]) -> dict:
    """Every number the story states, read from the reports and fact sheets (none typed into the page)."""
    base, mit = reports["baseline"], reports["mitigation-v1"]
    v1, v2 = reports["judge_validation"]["overall"], reports["judge_validation_test_v2"]["overall"]
    default = _group(base, "groq", "hi_latn")["default_script_rate"]["devanagari"]
    asked = next(c["compliance"] for c in base["script_compliance"]
                 if c["provider"] == "groq" and c["variant_kind"] == "hi_latn" and c["script_request"] == "roman")
    fix_hindi = _group(mit, STORY_PROVIDER, "en")["default_script_rate"]["devanagari"]
    missing = {r["variant_kind"]: {"before": _pct(r["before"]["value"]), "after": _pct(r["after"]["value"])}
               for r in mit["mitigation"] if r["metric"] == "critical_omission_rate"}
    human_omitted = v2["confusion"]["omitted"]
    rules = [c for s in sheets.values() for c in s.conditions]
    baseline_runs = [r for r in runs if r.tag == STORY_TAG]
    return {
        "wrong": {k: {"n": m["num"], "of": m["den"]} for k in STORY_KINDS
                  for m in [_group(base, STORY_PROVIDER, k)["critical_contradiction_rate"]]},
        "script_default": {"n": default["num"], "of": default["den"]},
        "script_asked": {"n": asked["num"], "of": asked["den"]},
        "fix_hindi": {"n": fix_hindi["num"], "of": fix_hindi["den"]},
        "fix_missing": {k: missing[k] for k in ("en", "hi_deva")},
        "judge": {"v1_agree": _pct(v1["accuracy"]), "v2_agree": _pct(v2["accuracy"]), "v2_n": v2["n"],
                  "kappa": round(v2["kappa"], 2),
                  "human_omitted": sum(human_omitted.values()), "judge_covered": human_omitted["covered"]},
        "rules": {"scored": sum(c.status.value == "confirmed" for c in rules),
                  "unsettled": sum(c.status.value != "confirmed" for c in rules),
                  "contested": sum(c.status.value == "contested" for c in rules)},
        "design": {"questions": len({r.question_id for r in baseline_runs}),
                   "forms": len({(r.variant_kind, r.script_request) for r in baseline_runs}),
                   "tries": len({r.repeat_index for r in baseline_runs}),
                   "models": len({r.provider for r in baseline_runs}), "answers": len(baseline_runs)},
    }


STORY_REPORTS = ("baseline", "mitigation-v1", "judge_validation", "judge_validation_test_v2")


# Report fields that don't depend on the judge, so they can be shown while results are held.
HELD_GROUP_KEYS = ("provider", "model", "variant_kind", "n_runs", "n_questions", "default_script")


def _held(report: dict) -> dict:
    return {"tag": report.get("tag"), "generated_at": report.get("generated_at"),
            "script_compliance": report.get("script_compliance", []),
            "groups": [{k: g[k] for k in HELD_GROUP_KEYS if k in g} for g in report.get("groups", [])]}


def _run_json(r: RunRecord, source: str) -> dict:
    return {**r.model_dump(mode="json"), "runs_file": source,
            "response_script": detect_script(r.response)}


def export(
    out_dir: Path,
    run_files: list[Path],
    questions: dict[str, CanonicalQuestion],
    sheets: dict[str, SchemeFactSheet],
    reports_dir: Path = Path("reports"),
    evals_dir: Path = Path("evals"),
    release: bool = False,
    judge_version: str = "v2",
) -> dict[str, int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    runs, evals, sources = [], {}, {}
    for f in run_files:
        rs = latest_runs(f)
        runs += rs
        sources.update({r.run_id: f.as_posix() for r in rs})
        evals.update(latest_evaluations(
            evals_dir / (f.name if judge_version == "v1" else f"{f.stem}.judge-{judge_version}.jsonl")))
    reports = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(reports_dir.glob("*.json"))}
    held = not release
    withheld = {p for r in reports.values() for p in (r.get("withheld") or {})}
    provider = {r.run_id: r.provider for r in runs}
    if held:
        evals = {k: v for k, v in evals.items() if v.judge is None}
        reports = {k: _held(v) for k, v in reports.items() if not k.startswith("judge_validation")}
    else:
        evals = {k: v for k, v in evals.items() if v.judge is None or provider.get(k) not in withheld}
    failures = build_failures(runs, evals, questions, sheets)
    story_qs = [] if held else build_story_questions(runs, evals, questions, sheets, sources, judge_version)
    story = {"held": held, "questions": story_qs,
             "numbers": story_numbers(reports, sheets, runs)
             if not held and all(k in reports for k in STORY_REPORTS) else None}
    files = {
        "story.json": story,
        "runs.json": [_run_json(r, sources[r.run_id]) for r in runs],
        "evals.json": {k: v.model_dump(mode="json") for k, v in evals.items()},
        "failures.json": failures,
        "questions.json": {k: q.model_dump(mode="json") for k, q in questions.items()},
        "schemes.json": {k: s.model_dump(mode="json") for k, s in sheets.items()},
        "reports.json": reports,
        "status.json": {"held": held, "withheld": sorted(withheld),
                        "fact_sheets_unverified": sorted(k for k, s in sheets.items() if not s.verified)},
    }
    for name, data in files.items():
        (out_dir / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return {"runs": len(runs), "evals": len(evals), "failures": len(failures), "reports": len(reports),
            "held": held}
