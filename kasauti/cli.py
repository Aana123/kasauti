"""Kasauti command line: python -m kasauti.cli <command>."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from kasauti.io import read_jsonl
from kasauti.pilot import PILOT_FILE
from kasauti.providers import get_provider
from kasauti.providers.http import RateLimitError
from kasauti.runner import (
    REPEATS, call, format_error, format_quota, latest_runs, load_variants, run_matrix,
)
from kasauti.schema import RunRecord, ScriptRequest

app = typer.Typer(no_args_is_help=True, add_completion=False)

DEFAULT_QUESTIONS = Path("data/questions/canonical.yaml")
DEFAULT_SCHEMES = Path("data/schemes")
DEFAULT_VARIANTS = Path("data/variants")


def _finish(stopped: Optional[str], remaining: int, left: str, done: str) -> None:
    """Shared ending of `run` and `evaluate`: exit 2 when a rate limit stopped the batch."""
    if stopped:
        typer.echo(f"stopped on rate limit: {stopped}", err=True)
    if remaining:
        typer.echo(left)
        if stopped:
            raise typer.Exit(2)
    else:
        typer.echo(done)


@app.command()
def run(
    out: Path = typer.Option(..., help="RunRecord JSONL to append to (also used to resume)"),
    variants: Path = typer.Option(DEFAULT_VARIANTS, exists=True, help="Variants JSONL or directory"),
    provider: str = typer.Option("mock"),
    model: Optional[str] = typer.Option(None),
    repeats: int = typer.Option(REPEATS, min=1),
    tag: str = typer.Option("baseline"),
    system: Optional[str] = typer.Option(None, help="System prompt"),
    system_prompt_file: Optional[Path] = typer.Option(
        None, exists=True, help="Read the system prompt from a file (e.g. data/prompts/mitigation-v1.txt)"),
    script_request: Optional[list[ScriptRequest]] = typer.Option(
        None, help="Only these script requests (repeatable); mitigation uses --script-request none"),
):
    """Run variants × repeats on one provider. Resumable: re-run the same command until done.

    Stops at the first rate-limit error and prints the remaining quota, so it can
    be run once a day on a free tier.
    """
    if system and system_prompt_file:
        typer.echo("use --system or --system-prompt-file, not both", err=True)
        raise typer.Exit(1)
    if system_prompt_file:
        system = system_prompt_file.read_text(encoding="utf-8").strip()
    p = get_provider(provider, model)
    s = run_matrix(load_variants(variants), p, out, repeats=repeats, tag=tag, system=system,
                   script_requests=set(script_request) if script_request else None)
    for qid, ids in s.unreviewed.items():
        typer.echo(f"skip {qid}: not reviewed ({', '.join(i.split(':', 1)[1] for i in ids)} "
                   f"lack equivalence_checked); approve with `review <id> --approve`")
    typer.echo(f"{p.name}/{p.model} [{tag}]: {s.planned} planned, {s.skipped} already done, "
               f"{s.redo} cut-off redos (run first), {s.ok} ok, {s.errors} errors this session -> {out}")
    typer.echo(f"quota: {format_quota(s.quota)}")
    cut = [r for r in latest_runs(out) if r.hit_token_limit]
    if cut:
        typer.echo(f"WARNING: {len(cut)} runs hit the output-token limit (reply cut off; "
                   "excluded downstream; redone once if no explicit limit was sent):", err=True)
        for r in cut:
            typer.echo(f"  {r.run_id}  {r.variant_id} #{r.repeat_index}  {r.provider}/{r.model}  "
                       f"finish_reason={r.finish_reason}  limit={r.output_token_limit}", err=True)
    _finish(s.stopped, s.remaining, f"{s.remaining} runs left; re-run the same command to resume.",
            "all runs complete.")


@app.command()
def replay(
    run_id: str = typer.Argument(...),
    runs: Path = typer.Option(..., exists=True, help="RunRecord JSONL containing run_id"),
    as_json: bool = typer.Option(False, "--json", help="Print one JSON object (used by the dashboard)"),
):
    """Re-send one stored RunRecord with the same provider, model and system prompt."""
    record = next((r for r in read_jsonl(runs, RunRecord) if r.run_id == run_id), None)
    if record is None:
        typer.echo(f"run_id {run_id} not found in {runs}", err=True)
        raise typer.Exit(1)
    p = get_provider(record.provider, record.model)
    if p.params != record.params:
        typer.echo(f"warning: params differ: stored {record.params}, now {p.params}", err=True)
    limit = getattr(p, "output_token_limit", None)
    if limit != record.output_token_limit:
        typer.echo(f"note: output-token limit stored {record.output_token_limit} "
                   f"(None = provider default), now {limit}", err=True)
    response, latency_ms, error = call(p, record.prompt, record.system_prompt)
    if as_json:
        import json

        typer.echo(json.dumps({
            "run_id": run_id, "provider": record.provider, "model": record.model,
            "original": record.response, "original_created_at": record.created_at,
            "replay": None if error else response, "error": format_error(error) if error else None,
            "identical": None if error else response == record.response, "latency_ms": latency_ms,
            "finish_reason": getattr(p, "last_finish_reason", None),
            "output_token_limit": limit, "original_output_token_limit": record.output_token_limit,
        }, ensure_ascii=False))
        raise typer.Exit(1 if error else 0)
    if error:
        typer.echo(f"replay failed: {format_error(error)}", err=True)
        raise typer.Exit(1)
    typer.echo(f"--- original ({record.created_at})\n{record.response}")
    typer.echo(f"--- replay\n{response}")
    typer.echo(f"--- identical: {response == record.response}")


@app.command()
def generate(
    questions: Path = typer.Option(DEFAULT_QUESTIONS, exists=True),
    out: Path = typer.Option(DEFAULT_VARIANTS, help="Directory for <question_id>.jsonl"),
    translator: str = typer.Option("gemini"),
    back_translator: str = typer.Option("groq", help="Use a different model from the translator"),
    only: Optional[list[str]] = typer.Option(None, help="Question id(s) to generate"),
    pilot: Path = typer.Option(PILOT_FILE, exists=True, help="Hand-written hi_latn text for pilot_id questions"),
    force: bool = typer.Option(False, help="Regenerate files that exist (never human-reviewed ones)"),
):
    """Generate the 5 variants per canonical question, with back-translations."""
    from kasauti.io import load_questions
    from kasauti.pilot import pilot_questions
    from kasauti.variants import (
        TRANSLATION_PARAMS, generate_variants, has_human_review, variants_path, write_variants,
    )

    tr = get_provider(translator, params=TRANSLATION_PARAMS)
    bt = get_provider(back_translator, params=TRANSLATION_PARAMS)
    human_hi_latn = pilot_questions(pilot)
    failed = []
    for q in load_questions(questions):
        if only and q.id not in only:
            continue
        path = variants_path(out, q.id)
        if has_human_review(path):
            typer.echo(f"skip {q.id}: human-reviewed, never overwritten")
            continue
        if path.exists() and not force:
            typer.echo(f"skip {q.id}: exists (use --force)")
            continue
        try:
            if q.pilot_id and q.pilot_id not in human_hi_latn:
                raise KeyError(f"pilot_id {q.pilot_id} has no hi_latn question in {pilot}")
            human = human_hi_latn[q.pilot_id] if q.pilot_id else None
            write_variants(path, generate_variants(q, tr, bt, human_hi_latn=human))
        except Exception as e:
            failed.append(q.id)
            typer.echo(f"FAIL {q.id}: {type(e).__name__}: {e}", err=True)
            continue
        typer.echo(f"wrote {path}")
    from kasauti.review import write_review_sheet

    typer.echo(f"review sheet: {write_review_sheet(load_questions(questions), out)}")
    if failed:
        typer.echo(f"{len(failed)} failed: {', '.join(failed)} (re-run to resume)", err=True)
        raise typer.Exit(1)


@app.command()
def review(
    variant_id: str = typer.Argument(..., help="<question_id>:<kind>:<script_request>"),
    approve: bool = typer.Option(False, "--approve", help="Set equivalence_checked: true"),
    text: Optional[str] = typer.Option(None, help="Replace the text (marks human_edited, re-back-translates)"),
    questions: Path = typer.Option(DEFAULT_QUESTIONS, exists=True),
    variants_dir: Path = typer.Option(DEFAULT_VARIANTS),
    back_translator: str = typer.Option("groq"),
):
    """Show a variant; approve it, or replace its text. With neither flag, just show it."""
    from kasauti.io import load_questions
    from kasauti.review import ReviewError, _load, approve as do_approve, replace_text, write_review_sheet
    from kasauti.variants import TRANSLATION_PARAMS, ScriptMismatch

    if approve and text is not None:
        typer.echo("use --approve or --text, not both: check the new back-translation first", err=True)
        raise typer.Exit(1)
    try:
        if approve:
            changed = [do_approve(variants_dir, variant_id)]
        elif text is not None:
            bt = get_provider(back_translator, params=TRANSLATION_PARAMS)
            changed = replace_text(variants_dir, variant_id, text, bt)
        else:
            _, variants, i = _load(variants_dir, variant_id)
            changed = [variants[i]]
    except (ReviewError, ScriptMismatch) as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(1)
    except RateLimitError as e:
        typer.echo(f"rate limited, nothing written; try again after the quota resets: {e}", err=True)
        raise typer.Exit(2)
    for v in changed:
        source = v.text_source.value if v.text_source else None
        typer.echo(f"--- {v.id}  text_source={source}  equivalence_checked={v.equivalence_checked}")
        typer.echo(f"text: {v.text}\nback: {v.back_translation}")
    if approve or text is not None:
        write_review_sheet(load_questions(questions), variants_dir)


def _ground_truth(questions: Path, schemes: Path):
    from kasauti.io import load_fact_sheets, load_questions

    return {q.id: q for q in load_questions(questions)}, load_fact_sheets(schemes)


@app.command("sample-labels")
def sample_labels_cmd(
    runs: Path = typer.Option(Path("runs/baseline.jsonl"), exists=True),
    out: Path = typer.Option(Path("data/labels/to_label.csv")),
    per_model: int = typer.Option(30, min=1),
    provider: Optional[list[str]] = typer.Option(None, help="Only top up these providers (repeatable)"),
    exclude: Optional[list[Path]] = typer.Option(
        None, exists=True, help="Label files whose pairs must not be drawn again, e.g. the development set"),
    questions: Path = typer.Option(DEFAULT_QUESTIONS, exists=True),
    schemes: Path = typer.Option(DEFAULT_SCHEMES, exists=True),
):
    """Sample random (run, condition) pairs for human labelling; re-run to top up a model."""
    from kasauti.labels import LabelledFileError, labelled_path, read_label_rows, sample_labels
    from kasauti.runner import latest_runs

    qs, sheets = _ground_truth(questions, schemes)
    excluded = {(r["run_id"], r["condition_id"]) for f in exclude or [] for r in read_label_rows(f)}
    try:
        added = sample_labels(latest_runs(runs), qs, sheets, out, per_model=per_model,
                              providers=set(provider) if provider else None, exclude=excluded)
    except LabelledFileError as e:
        typer.echo(str(e), err=True)
        raise typer.Exit(1)
    for p, n in added.items():
        typer.echo(f"{p}: +{n} pairs")
    typer.echo(f"wrote {out}; copy it to {labelled_path(out)} and label `status` there "
               "(covered / omitted / contradicted)")


@app.command()
def evaluate(
    runs: Path = typer.Option(..., exists=True, help="RunRecord JSONL, e.g. runs/baseline.jsonl"),
    out: Optional[Path] = typer.Option(None, help="Default: evals/<runs file name>"),
    judge: str = typer.Option("gemini", help="Judge provider, fixed for the study"),
    judge_version: str = typer.Option("v1", help="v1, or the v2 draft (SPEC 5.1); each has its own eval file"),
    provider: Optional[list[str]] = typer.Option(None, help="Only runs from these target providers"),
    question: Optional[list[str]] = typer.Option(None, help="Only runs of these question ids (repeatable)"),
    run_ids_from: Optional[Path] = typer.Option(
        None, exists=True, help="Only runs whose run_id is in this CSV, e.g. data/labels/test_selection_30.csv"),
    scripts_only: bool = typer.Option(False, help="Score script-request runs only; no judge calls"),
    limit: Optional[int] = typer.Option(None, min=1, help="Max judge calls this session"),
    questions: Path = typer.Option(DEFAULT_QUESTIONS, exists=True),
    schemes: Path = typer.Option(DEFAULT_SCHEMES, exists=True),
):
    """Judge condition coverage and refusals (none runs); score script compliance (script-request runs).

    Resumable and quota-aware like `run`: re-run the same command until nothing is left.
    """
    from kasauti.evaluate import JUDGE_PARAMS, JUDGE_SYSTEMS, evaluate_runs
    from kasauti.runner import latest_runs

    if judge_version not in JUDGE_SYSTEMS:
        typer.echo(f"--judge-version must be one of {', '.join(JUDGE_SYSTEMS)}", err=True)
        raise typer.Exit(1)
    out = out or Path("evals") / (runs.name if judge_version == "v1" else f"{runs.stem}.judge-{judge_version}.jsonl")
    qs, sheets = _ground_truth(questions, schemes)
    unverified = sorted(k for k, s in sheets.items() if not s.verified)
    if unverified and not scripts_only:
        typer.echo(f"WARNING: fact sheets not verified: {', '.join(unverified)}; "
                   "results can't be reported until a human verifies them", err=True)
    from kasauti.labels import read_label_rows

    only = {row["run_id"] for row in read_label_rows(run_ids_from)} if run_ids_from else None
    selected = [r for r in latest_runs(runs) if (not provider or r.provider in provider)
                and (not question or r.question_id in question) and (only is None or r.run_id in only)]
    j = None if scripts_only else get_provider(judge, params=JUDGE_PARAMS)
    s = evaluate_runs(selected, qs, sheets, j, out, limit=limit, version=judge_version)
    typer.echo(f"{s.planned} runs: {s.skipped} already evaluated, {s.truncated} cut off (not evaluated), "
               f"{s.scripted} script-scored, "
               f"{s.judged} judged, {s.errors} errors this session -> {out}")
    _finish(s.stopped, s.remaining, f"{s.remaining} runs left to judge; re-run to resume.",
            "all runs evaluated.")


TEST_SELECTION = Path("data/labels/test_selection_30.csv")


@app.command("select-test-pairs")
def select_test_pairs_cmd(
    labels: Path = typer.Option(Path("data/labels/test_to_label.csv"), exists=True),
    runs: Path = typer.Option(Path("runs/baseline.jsonl"), exists=True),
    out: Path = typer.Option(TEST_SELECTION),
    per_model: int = typer.Option(15, min=1),
):
    """Final test set (SPEC 5.1): per target model, the pairs with the lowest sha256("run_id:condition_id")."""
    from kasauti.labels import read_label_rows, select_test_pairs, selection_digest, write_selection
    from kasauti.runner import latest_runs

    pairs = select_test_pairs(read_label_rows(labels), {r.run_id: r for r in latest_runs(runs)}, per_model)
    write_selection(pairs, out)
    typer.echo(f"wrote {len(pairs)} pairs to {out}; sha256 {selection_digest(pairs)}")


@app.command("validate-judge")
def validate_judge_cmd(
    evals: Path = typer.Option(Path("evals/baseline.jsonl"), exists=True),
    runs: Path = typer.Option(Path("runs/baseline.jsonl"), exists=True),
    labels: Path = typer.Option(Path("data/labels/human_labels.csv"), exists=True),
    selection: Optional[Path] = typer.Option(
        None, exists=True, help=f"Only these pairs count; default {TEST_SELECTION} for human_test_labels.csv"),
    out: Path = typer.Option(Path("reports/judge_validation.json")),
):
    """Judge vs human labels: kappa (95% CI), accuracy, false-omission rate, overall and per target model."""
    import json

    from kasauti.evaluate import latest_evaluations
    from kasauti.labels import read_label_rows, read_selection
    from kasauti.runner import latest_runs
    from kasauti.validate_judge import validate

    if selection is None and labels.name == "human_test_labels.csv":
        selection = TEST_SELECTION  # SPEC 5.1: the test set is these 30 pairs only
    result = validate(read_label_rows(labels), latest_evaluations(evals),
                      {r.run_id: r for r in latest_runs(runs)},
                      selection=read_selection(selection) if selection else None)
    if selection:
        typer.echo(f"selection: {selection} ({result['selection_size']} pairs; "
                   f"{result['not_selected']} label rows outside it ignored)")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    def f(x):
        return "n/a" if x is None else f"{x:.2f}"

    for name, a in [("overall", result["overall"]), *result["per_target_model"].items()]:
        ci = a["kappa_ci95"]
        ci_s = f" [{f(ci[0])}, {f(ci[1])}]" if ci else ""
        typer.echo(f"{name:>10}: n={a['n']}  kappa={f(a['kappa'])}{ci_s}  accuracy={f(a['accuracy'])}  "
                   f"false-omission={f(a['false_omission_rate'])}")
    for w in result["warnings"]:
        typer.echo(f"WARNING: {w}", err=True)
    typer.echo(f"wrote {out}")


@app.command()
def report(
    runs: Path = typer.Option(Path("runs/baseline.jsonl"), exists=True),
    evals: Optional[Path] = typer.Option(None, help="Default: the --judge-version eval file for --runs"),
    judge_version: str = typer.Option("v2", help="Which judge's evals to report (SPEC 5.1: v2)"),
    out: Optional[Path] = typer.Option(None, help="Default: reports/<tag>.json"),
    compare_to: Optional[Path] = typer.Option(None, exists=True, help="Baseline report JSON for before/after"),
    baseline_runs: Optional[Path] = typer.Option(
        None, exists=True, help="Mitigation: baseline runs for paired before/after on the same questions"),
    judge_validation: Path = typer.Option(Path("reports/judge_validation_test_v2.json")),
    questions: Path = typer.Option(DEFAULT_QUESTIONS, exists=True),
    schemes: Path = typer.Option(DEFAULT_SCHEMES, exists=True),
):
    """Compute every SPEC §4 metric with 95% bootstrap CIs over questions; print a summary table."""
    import json

    from kasauti.evaluate import latest_evaluations
    from kasauti.report import build_report, compare, mitigation_comparison, summary_table
    from kasauti.runner import latest_runs, superseded_records

    def evals_for(r: Path) -> Path:
        return Path("evals") / (r.name if judge_version == "v1" else f"{r.stem}.judge-{judge_version}.jsonl")

    tag = runs.stem
    evals = evals or evals_for(runs)
    out = out or Path("reports") / f"{tag}.json"
    qs, sheets = _ground_truth(questions, schemes)
    jv = json.loads(judge_validation.read_text(encoding="utf-8")) if judge_validation.exists() else None
    rep = build_report(latest_runs(runs), latest_evaluations(evals), qs, sheets, tag, judge_validation=jv,
                       superseded=superseded_records(runs))
    if compare_to:
        before = json.loads(compare_to.read_text(encoding="utf-8"))
        rep["compared_to"] = before["tag"]
        rep["comparison"] = compare(before, rep)
    if baseline_runs:
        rep["mitigation_baseline"] = baseline_runs.stem
        rep["mitigation"] = mitigation_comparison(
            latest_runs(baseline_runs), latest_evaluations(evals_for(baseline_runs)),
            latest_runs(runs), latest_evaluations(evals), qs, sheets)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    typer.echo(summary_table(rep))
    typer.echo(f"\nwrote {out}")


@app.command("export-dashboard")
def export_dashboard(
    runs: Optional[list[Path]] = typer.Option(None, help="Run files (default: every runs/*.jsonl)"),
    out: Path = typer.Option(Path("dashboard/public/data")),
    questions: Path = typer.Option(DEFAULT_QUESTIONS, exists=True),
    schemes: Path = typer.Option(DEFAULT_SCHEMES, exists=True),
    release_results: bool = typer.Option(
        False, "--release-results", help="Show judge results. Only when the project owner has approved (SPEC 5.1)"),
    judge_version: str = typer.Option("v2", help="Which judge's evals to export"),
):
    """Export reports, runs, evaluations, failures and fact sheets for the dashboard."""
    from kasauti.export import export

    qs, sheets = _ground_truth(questions, schemes)
    counts = export(out, runs or sorted(Path("runs").glob("*.jsonl")), qs, sheets, release=release_results,
                    judge_version=judge_version)
    held = counts.pop("held")
    unverified = sorted(k for k, s in sheets.items() if not s.verified)
    if unverified and release_results:
        typer.echo(f"WARNING: fact sheets not signed off (verified: false): {', '.join(unverified)}; "
                   "the dashboard marks omission results provisional", err=True)
    typer.echo(", ".join(f"{v} {k}" for k, v in counts.items()) + f" -> {out}")
    if held:
        typer.echo("results held: no judge verdicts exported (release with --release-results, owner's call)")


if __name__ == "__main__":
    app()
