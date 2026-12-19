"""Kasauti command line: python -m kasauti.cli <command>."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Optional

import typer

from kasauti.io import append_jsonl, read_jsonl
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
def generate():
    """Generate hi_deva / hi_latn variants with back-translation."""
    _not_yet("M2")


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
