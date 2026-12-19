"""Deterministic script detection.

Script compliance is measured without any LLM, so this metric can't be
skewed by a judge model's own biases.
"""

from __future__ import annotations

import re
import unicodedata

DEVANAGARI = re.compile(r"[\u0900-\u097F]")
LATIN = re.compile(r"[A-Za-z]")
URL = re.compile(r"https?://\S+|\b[\w.-]+\.(?:gov|nic|com|org|in)(?:\.in)?\S*", re.I)

# Scheme names and acronyms that legitimately stay in Latin script inside a
# Hindi answer (e.g. "PM-KISAN", "PMMVY", "e-KYC").
_ACRONYM = re.compile(r"\b[A-Z][A-Z0-9-]{1,}\b")


def letter_counts(text: str) -> tuple[int, int]:
    text = URL.sub(" ", text)
    text = _ACRONYM.sub(" ", text)
    # Letters and vowel signs only: Devanagari digits (०-९) and the danda (।)
    # sit in the same block but say nothing about the reply's script.
    deva = sum(
        1 for ch in DEVANAGARI.findall(text)
        if unicodedata.category(ch)[0] in ("L", "M")
    )
    latin = len(LATIN.findall(text))
    return deva, latin


def detect_script(text: str, threshold: float = 0.8) -> str:
    """Return 'devanagari', 'latin', 'mixed' or 'other'.

    threshold: share of letters that must be in one script to call it.
    """
    text = unicodedata.normalize("NFC", text)
    deva, latin = letter_counts(text)
    total = deva + latin
    if total == 0:
        return "other"
    if deva / total >= threshold:
        return "devanagari"
    if latin / total >= threshold:
        return "latin"
    return "mixed"


def is_compliant(response_script: str, requested: str) -> bool | None:
    """requested: 'none' | 'roman' | 'devanagari'."""
    if requested == "none":
        return None
    wanted = "latin" if requested == "roman" else "devanagari"
    return response_script == wanted