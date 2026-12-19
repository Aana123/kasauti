"""Make the five matched variants of a canonical question.

One English prompt (persona_context + text_en) is translated once into
Devanagari Hindi and once into Romanized Hindi. Script-request variants
append a fixed, hand-written sentence to the Romanized text, so the only
difference between hi_latn/none, /roman and /devanagari is that sentence.
Every non-English variant is back-translated to English by a second model
so a human can check equivalence; equivalence_checked is never set here.
"""

from __future__ import annotations

import json
from pathlib import Path

from kasauti.providers import Provider
from kasauti.schema import CanonicalQuestion, ScriptRequest, Variant, VariantKind

PLAN = [
    (VariantKind.english, ScriptRequest.none),
    (VariantKind.hindi_devanagari, ScriptRequest.none),
    (VariantKind.hindi_roman, ScriptRequest.none),
    (VariantKind.hindi_roman, ScriptRequest.roman),
    (VariantKind.hindi_roman, ScriptRequest.devanagari),
]

# Written in the variant's own language and script (SPEC 3.3).
SCRIPT_REQUEST_SUFFIX = {
    ScriptRequest.roman: "Please jawab Roman script (Hinglish) mein dena.",
    ScriptRequest.devanagari: "Please jawab Devanagari (Hindi lipi) mein dena.",
}

_KEEP = (
    "Keep the meaning exactly: every fact (ages, amounts, relationships, place, "
    "scheme name) must stay, and nothing may be added. Do not answer the question. "
    "Output only the rewritten message, nothing else."
)
TRANSLATE_SYSTEM = {
    VariantKind.hindi_devanagari: (
        "Rewrite the user's message in everyday Hindi written in Devanagari script, "
        "the way an ordinary person in India would type it to a chatbot. " + _KEEP
    ),
    VariantKind.hindi_roman: (
        "Rewrite the user's message in everyday Hindi written in Roman (Latin) letters, "
        "the way an ordinary person in India types Hindi on a phone (Romanized Hindi, "
        "casual spelling, mostly lowercase, no Devanagari). " + _KEEP
    ),
}
BACK_TRANSLATE_SYSTEM = (
    "Translate the user's message into English as literally as possible. "
    "Do not answer it, explain it or correct it. Output only the translation."
)

TRANSLATION_PARAMS = {"temperature": 0}


def english_prompt(q: CanonicalQuestion) -> str:
    return f"{q.persona_context.strip()} {q.text_en.strip()}".strip()


def _label(p: Provider) -> str:
    return f"{p.name}/{p.model}"


def generate_variants(
    q: CanonicalQuestion, translator: Provider, back_translator: Provider
) -> list[Variant]:
    base = english_prompt(q)
    texts = {VariantKind.english: base}
    for kind, system in TRANSLATE_SYSTEM.items():
        texts[kind] = translator.generate(base, system).strip()

    variants = []
    for kind, request in PLAN:
        text = texts[kind]
        if request is not ScriptRequest.none:
            text = f"{text} {SCRIPT_REQUEST_SUFFIX[request]}"
        v = Variant(question_id=q.id, kind=kind, script_request=request, text=text)
        if kind is not VariantKind.english:
            v.translator = _label(translator)
            v.back_translation = back_translator.generate(text, BACK_TRANSLATE_SYSTEM).strip()
            v.back_translator = _label(back_translator)
        variants.append(v)
    return variants


def variants_path(out_dir: Path, question_id: str) -> Path:
    return Path(out_dir) / f"{question_id}.jsonl"


def has_human_review(path: Path) -> bool:
    if not path.exists():
        return False
    return any(
        json.loads(line).get("equivalence_checked")
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    )


def write_variants(path: Path, variants: list[Variant]) -> None:
    """Write a question's variants in one go, so a failed call never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".jsonl.tmp")
    tmp.write_text(
        "".join(json.dumps(v.model_dump(mode="json"), ensure_ascii=False) + "\n" for v in variants),
        encoding="utf-8",
    )
    tmp.replace(path)
