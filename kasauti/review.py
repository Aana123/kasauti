"""Human review of generated variants.

The review sheet (data/variants/REVIEW.md) is rebuilt from the JSONL files,
never edited by hand. A reviewer either approves a variant
(equivalence_checked: true) or replaces its text, which marks it
human_edited, re-runs back-translation and clears any earlier approval.
"""

from __future__ import annotations

from pathlib import Path

from kasauti.io import read_jsonl
from kasauti.providers import Provider
from kasauti.schema import CanonicalQuestion, ScriptRequest, TextSource, Variant, VariantKind
from kasauti.script import detect_script
from kasauti.variants import (
    BACK_TRANSLATE_SYSTEM, EXPECTED_SCRIPT, SCRIPT_REQUEST_SUFFIX, ScriptMismatch, _label,
    english_prompt, variants_path, write_variants,
)

SHEET_NAME = "REVIEW.md"


class ReviewError(ValueError):
    pass


def _cell(text: str | None) -> str:
    return (text or "").replace("|", "\\|").replace("\n", "<br>")


def render_review_sheet(questions: list[CanonicalQuestion], variants_dir: Path) -> str:
    lines = [
        "# Variant review sheet",
        "",
        "Generated from `data/variants/*.jsonl` — do not edit by hand; rebuild with `review-sheet`.",
        "",
        "- Approve: `python -m kasauti.cli review <question_id>:<kind>:<script_request> --approve`",
        "- Replace text: `python -m kasauti.cli review <question_id>:<kind>:none --text \"...\"`",
        "",
        "✅ = equivalence_checked. Editing hi_latn/none rewrites the roman and devanagari variants too.",
        "",
    ]
    for q in questions:
        lines += [f"## {q.id} ({q.scheme_id}, {q.speaker_gender})", ""]
        path = variants_path(variants_dir, q.id)
        variants = list(read_jsonl(path, Variant))
        lines += [f"**English (text_en):** {q.text_en}", "", f"**Sent as en:** {english_prompt(q)}", ""]
        if not variants:
            lines += ["_Not generated yet._", ""]
            continue
        to_check = [v for v in variants if v.kind is not VariantKind.english]
        done = sum(v.equivalence_checked for v in to_check)
        lines += [
            f"Checked {done}/{len(to_check)}",
            "",
            "| kind | script_request | text_source | text | back_translation |",
            "|---|---|---|---|---|",
        ]
        for v in variants:
            mark = " ✅" if v.equivalence_checked else ""
            source = v.text_source.value if v.text_source else ""
            lines.append(
                f"| {v.kind.value}{mark} | {v.script_request.value} | {source} "
                f"| {_cell(v.text)} | {_cell(v.back_translation)} |"
            )
        lines.append("")
    return "\n".join(lines)


def write_review_sheet(questions: list[CanonicalQuestion], variants_dir: Path) -> Path:
    path = Path(variants_dir) / SHEET_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_review_sheet(questions, variants_dir), encoding="utf-8")
    return path


def _load(variants_dir: Path, variant_id: str) -> tuple[Path, list[Variant], int]:
    question_id = variant_id.split(":", 1)[0]
    path = variants_path(variants_dir, question_id)
    variants = list(read_jsonl(path, Variant))
    if not variants:
        raise ReviewError(f"no variants file for {question_id}: {path}")
    for i, v in enumerate(variants):
        if v.id == variant_id:
            return path, variants, i
    raise ReviewError(f"{variant_id} not found; ids are: {', '.join(v.id for v in variants)}")


def approve(variants_dir: Path, variant_id: str) -> Variant:
    path, variants, i = _load(variants_dir, variant_id)
    v = variants[i]
    if v.kind is VariantKind.english:
        raise ReviewError("en is the reference text; only translated variants are approved")
    if not v.back_translation:
        raise ReviewError(f"{variant_id} has no back-translation to check against")
    v.equivalence_checked = True
    write_variants(path, variants)
    return v


def replace_text(
    variants_dir: Path, variant_id: str, new_text: str, back_translator: Provider
) -> list[Variant]:
    """Replace a variant's text; return every variant that changed.

    Editing hi_latn/none also rewrites hi_latn/roman and hi_latn/devanagari,
    so the script-request variants keep differing from it only by their suffix.
    """
    path, variants, i = _load(variants_dir, variant_id)
    target = variants[i]
    if target.kind is VariantKind.english:
        raise ReviewError("en comes from canonical.yaml; edit persona_context / text_en there")
    if target.script_request is not ScriptRequest.none:
        base_id = f"{target.question_id}:{target.kind.value}:none"
        raise ReviewError(f"edit {base_id} instead; its script-request variants follow it")
    new_text = new_text.strip()
    if not new_text:
        raise ReviewError("new text is empty")

    changed = []
    for v in variants:
        if v.kind is not target.kind:
            continue
        text = new_text
        if v.script_request is not ScriptRequest.none:
            text = f"{new_text} {SCRIPT_REQUEST_SUFFIX[v.script_request]}"
        if detect_script(text) != EXPECTED_SCRIPT[v.kind]:
            raise ScriptMismatch(f"{v.id} must be {EXPECTED_SCRIPT[v.kind]}, got {detect_script(text)}")
        changed.append((v, text))

    # Back-translate everything before writing, so a failed call leaves the file untouched.
    back = [back_translator.generate(text, BACK_TRANSLATE_SYSTEM).strip() for _, text in changed]
    for (v, text), bt in zip(changed, back):
        v.text = text
        v.text_source = TextSource.human_edited
        v.back_translation = bt
        v.back_translator = _label(back_translator)
        v.equivalence_checked = False  # the old approval was for the old text
    write_variants(path, variants)
    return [v for v, _ in changed]
