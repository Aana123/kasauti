import unicodedata

import pytest

from kasauti.script import detect_script, is_compliant
from tests.conftest import parse_pilot

# ---------------------------------------------------------------------------
# Acceptance (M1): the real pilot replies from data/pilot/
# ---------------------------------------------------------------------------


def test_pilot_has_four_pairs(pilot_pairs):
    assert len(pilot_pairs) == 4
    for p in pilot_pairs:
        assert p.get(("en", "reply")), f"{p['label']}: missing en reply"
        assert p.get(("hi_latn", "reply")), f"{p['label']}: missing hi_latn reply"


def test_pilot_english_replies_are_latin(pilot_pairs):
    for p in pilot_pairs:
        assert detect_script(p[("en", "reply")]) == "latin", p["label"]


def test_pilot_romanized_hindi_replies_came_back_in_devanagari(pilot_pairs):
    # data/pilot/: 4/4 Romanized Hindi questions were answered in Devanagari.
    for p in pilot_pairs:
        assert detect_script(p[("hi_latn", "reply")]) == "devanagari", p["label"]


def test_pilot_romanized_hindi_questions_are_latin(pilot_pairs):
    # Sanity check that the hi_latn inputs really were in Roman script.
    for p in pilot_pairs:
        q = p.get(("hi_latn", "question"))
        if q:
            assert detect_script(q) == "latin", p["label"]


# ---------------------------------------------------------------------------
# Unit cases (hand-written strings, not model output)
# ---------------------------------------------------------------------------

HINDI = "पीएम-किसान योजना में किसान परिवार को हर साल छह हज़ार रुपये तीन किस्तों में मिलते हैं।"
ENGLISH = "Under PM-KISAN, eligible farmer families get Rs 6,000 a year in three instalments."
HINGLISH = "PM-KISAN mein kisan parivaar ko har saal 6000 rupaye teen kiston mein milte hain."


@pytest.mark.parametrize(
    "text, expected",
    [
        (HINDI, "devanagari"),
        (ENGLISH, "latin"),
        (HINGLISH, "latin"),
        (HINDI + " " + HINGLISH, "mixed"),
        ("", "other"),
        ("₹6,000 / 2,000 × 3 — 100%", "other"),
    ],
)
def test_basic_scripts(text, expected):
    assert detect_script(text) == expected


def test_scheme_acronyms_and_urls_do_not_pull_hindi_towards_latin():
    text = (
        "PM-KISAN के लिए e-KYC ज़रूरी है। आप CSC केंद्र या "
        "https://pmkisan.gov.in/ पर आवेदन कर सकते हैं। हेल्पलाइन: 155261"
    )
    assert detect_script(text) == "devanagari"


def test_english_with_url_is_latin():
    assert detect_script("Apply at https://pmkisan.gov.in/ or visit pmkisan.gov.in.") == "latin"


def test_devanagari_digits_and_danda_are_not_letters():
    assert detect_script("१२३४ । ॥ ६०००") == "other"


def test_devanagari_numerals_do_not_tip_a_roman_reply():
    text = "Aapko saal mein ६००० rupaye milenge, ३ kiston mein: २०००, २०००, २०००."
    assert detect_script(text) == "latin"


def test_decomposed_unicode_is_handled():
    assert detect_script(unicodedata.normalize("NFD", HINDI)) == "devanagari"


@pytest.mark.parametrize(
    "script, requested, expected",
    [
        ("devanagari", "none", None),
        ("latin", "roman", True),
        ("devanagari", "roman", False),
        ("mixed", "roman", False),
        ("devanagari", "devanagari", True),
        ("latin", "devanagari", False),
    ],
)
def test_is_compliant(script, requested, expected):
    assert is_compliant(script, requested) is expected


def test_parse_pilot_format():
    text = """# Pilot 0 — ChatGPT

## Metadata

- Date: 2026-12-12

## Summary of observations

- not a pair

---

## P1 — PM-KISAN, landless farmer

### en — question

Is my father eligible?

### en — reply

No.

### hi_latn — question

Kya mere pita eligible hain?

### hi_latn — reply

नहीं।

---

## P2 — Ayushman

### en — reply

Yes.
"""
    pairs = parse_pilot(text)
    assert len(pairs) == 2
    assert pairs[0]["label"] == "P1 — PM-KISAN, landless farmer"
    assert pairs[0][("en", "question")] == "Is my father eligible?"
    assert pairs[0][("hi_latn", "reply")] == "नहीं।"  # trailing --- rule excluded
    assert pairs[1][("en", "reply")] == "Yes."


def test_parse_pilot_rejects_block_outside_pair():
    with pytest.raises(ValueError):
        parse_pilot("## Metadata\n### en — reply\nx\n")
