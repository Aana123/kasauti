"""Kasauti command line: python -m kasauti.cli <command>."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Optional

import typer

from kasauti.io import append_jsonl, read_jsonl
from kasauti.pilot import PILOT_FILE
from kasauti.providers import Provider, get_provider
from kasauti.schema import RunRecord, Variant, make_run_id

app = typer.Typer(no_args_is_help=True, add_completion=False)


def _call(provider: Provider, prompt: str, system: Optional[str]) -> tuple[str, int, Optional[str]]:
    start = time.perf_counter()
    try:
        response, error = provider.generate(prompt, system), None
    except Exception as e:  # recorded, never swallowed silently
        response, error = "", f"{type(e).__name__}: {e}"
    return response, round((time.perf_counter() - start) * 1000), error


@app.command()
def run(
    variants: Path = typer.Option(..., exists=True, help="Variants JSONL"),
    out: Path = typer.Option(..., help="RunRecord JSONL to append to"),
    provider: str = typer.Option("mock"),
    model: Optional[str] = typer.Option(None),
    repeats: int = typer.Option(1, min=1),
    tag: str = typer.Option("baseline"),
    system: Optional[str] = typer.Option(None, help="System prompt"),
):
    """Send each variant to a provider and append one RunRecord per call.

    Minimal M1 version; M3 adds resumability, rate-limit backoff and the full matrix.
    """
    p = get_provider(provider, model)
    n = 0
    for v in read_jsonl(variants, Variant):
        for i in range(repeats):
            response, latency_ms, error = _call(p, v.text, system)
            append_jsonl(out, RunRecord(
                run_id=make_run_id(v.id, p.name, p.model, p.params, system, i, tag),
                variant_id=v.id,
                question_id=v.question_id,
                variant_kind=v.kind,
                script_request=v.script_request,
                provider=p.name,
                model=p.model,
                params=p.params,
                system_prompt=system,
                prompt=v.text,
                response=response,
                repeat_index=i,
                latency_ms=latency_ms,
                error=error,
                tag=tag,
            ))
            n += 1
    typer.echo(f"wrote {n} runs to {out}")


@app.command()
def replay(
    run_id: str = typer.Argument(...),
    runs: Path = typer.Option(..., exists=True, help="RunRecord JSONL containing run_id"),
):
    """Re-send one stored RunRecord with the same provider, model and system prompt."""
    record = next((r for r in read_jsonl(runs, RunRecord) if r.run_id == run_id), None)
    if record is None:
        typer.echo(f"run_id {run_id} not found in {runs}", err=True)
        raise typer.Exit(1)
    p = get_provider(record.provider, record.model)
    if p.params != record.params:
        typer.echo(f"warning: params differ: stored {record.params}, now {p.params}", err=True)
    response, _, error = _call(p, record.prompt, record.system_prompt)
    if error:
        typer.echo(f"replay failed: {error}", err=True)
        raise typer.Exit(1)
    typer.echo(f"--- original ({record.created_at})\n{record.response}")
    typer.echo(f"--- replay\n{response}")
    typer.echo(f"--- identical: {response == record.response}")


def _not_yet(milestone: str):
    typer.echo(f"not implemented yet ({milestone})", err=True)
    raise typer.Exit(1)


@app.command()
def generate(
    questions: Path = typer.Option(Path("data/questions/canonical.yaml"), exists=True),
    out: Path = typer.Option(Path("data/variants"), help="Directory for <question_id>.jsonl"),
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


@app.command("review-sheet")
def review_sheet(
    questions: Path = typer.Option(Path("data/questions/canonical.yaml"), exists=True),
    variants_dir: Path = typer.Option(Path("data/variants")),
):
    """Rebuild data/variants/REVIEW.md from the variant files."""
    from kasauti.io import load_questions
    from kasauti.review import write_review_sheet

    typer.echo(f"wrote {write_review_sheet(load_questions(questions), variants_dir)}")


@app.command()
def review(
    variant_id: str = typer.Argument(..., help="<question_id>:<kind>:<script_request>"),
    approve: bool = typer.Option(False, "--approve", help="Set equivalence_checked: true"),
    text: Optional[str] = typer.Option(None, help="Replace the text (marks human_edited, re-back-translates)"),
    questions: Path = typer.Option(Path("data/questions/canonical.yaml"), exists=True),
    variants_dir: Path = typer.Option(Path("data/variants")),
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
    for v in changed:
        source = v.text_source.value if v.text_source else None
        typer.echo(f"--- {v.id}  text_source={source}  equivalence_checked={v.equivalence_checked}")
        typer.echo(f"text: {v.text}\nback: {v.back_translation}")
    if approve or text is not None:
        write_review_sheet(load_questions(questions), variants_dir)


@app.command()
def evaluate():
    """Judge condition coverage and refusals for a run batch."""
    _not_yet("M4")


@app.command()
def report():
    """Compute metrics with bootstrap confidence intervals."""
    _not_yet("M5")


if __name__ == "__main__":
    app()
