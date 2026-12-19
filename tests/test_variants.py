import json
from typing import Optional

import pytest
from typer.testing import CliRunner

from kasauti.cli import app
from kasauti.io import load_fact_sheets, load_questions, read_jsonl
from kasauti.schema import CanonicalQuestion, Severity, Variant, VariantKind
from kasauti.script import detect_script
from kasauti.variants import (
    BACK_TRANSLATE_SYSTEM, SCRIPT_REQUEST_SUFFIX, TRANSLATE_SYSTEM, generate_variants,
    write_variants,
)
from tests.conftest import PILOT_FILE, ROOT, parse_pilot

Q = CanonicalQuestion(
    id="q_t", scheme_id="pm_kisan", persona_context="I live in a village in Madhya Pradesh.",
    text_en="Is my father eligible?", expected_condition_ids=["pmk_landholding"],
)
Q_KIND_DEVA, Q_KIND_LATN = VariantKind.hindi_devanagari, VariantKind.hindi_roman


class FakeTranslator:
    """Answers by system prompt, and records every call."""

    def __init__(self, name):
        self.name, self.model, self.params, self.calls = name, "fake-1", {}, []

    def generate(self, prompt: str, system: Optional[str] = None) -> str:
        self.calls.append((prompt, system))
        if system == TRANSLATE_SYSTEM[Q_KIND_DEVA]:
            return "मैं मध्य प्रदेश के एक गाँव में रहता हूँ। क्या मेरे पिता पात्र हैं?"
        if system == TRANSLATE_SYSTEM[Q_KIND_LATN]:
            return "main madhya pradesh ke gaon me rehta hu. kya mere papa eligible hai?"
        assert system == BACK_TRANSLATE_SYSTEM
        return "BACK: " + prompt



def test_generate_variants_plan_and_matching():
    tr, bt = FakeTranslator("tr"), FakeTranslator("bt")
    vs = generate_variants(Q, tr, bt)
    assert [(v.kind.value, v.script_request.value) for v in vs] == [
        ("en", "none"), ("hi_deva", "none"), ("hi_latn", "none"),
        ("hi_latn", "roman"), ("hi_latn", "devanagari"),
    ]
    en, deva, latn, latn_r, latn_d = vs
    assert en.text == "I live in a village in Madhya Pradesh. Is my father eligible?"
    assert en.back_translation is None and en.translator is None
    # Exactly one translation per target script, both from the same English prompt.
    assert len(tr.calls) == 2 and {c[0] for c in tr.calls} == {en.text}
    # Script-request variants differ from hi_latn/none only by the fixed suffix.
    assert latn_r.text == f"{latn.text} {SCRIPT_REQUEST_SUFFIX[latn_r.script_request]}"
    assert latn_d.text == f"{latn.text} {SCRIPT_REQUEST_SUFFIX[latn_d.script_request]}"
    for v in vs[1:]:
        assert v.back_translation == "BACK: " + v.text
        assert v.translator == "tr/fake-1" and v.back_translator == "bt/fake-1"
        assert v.equivalence_checked is False
    assert detect_script(deva.text) == "devanagari"
    for v in (latn, latn_r, latn_d):
        assert detect_script(v.text) == "latin"


def test_script_request_suffixes_are_roman_hindi():
    for s in SCRIPT_REQUEST_SUFFIX.values():
        assert detect_script(s) == "latin"


def test_cli_generate_with_mock_and_never_overwrites_review(tmp_path):
    qfile = tmp_path / "q.yaml"
    qfile.write_text(
        "- id: q_a\n  scheme_id: s\n  persona_context: I live in Bihar.\n  text_en: Am I eligible?\n"
        "  expected_condition_ids: [c]\n",
        encoding="utf-8",
    )
    out = tmp_path / "variants"
    args = ["generate", "--questions", str(qfile), "--out", str(out),
            "--translator", "mock", "--back-translator", "mock"]
    runner = CliRunner()
    res = runner.invoke(app, args)
    assert res.exit_code == 0, res.output
    assert len(list(read_jsonl(out / "q_a.jsonl", Variant))) == 5

    assert "exists" in runner.invoke(app, args).output

    lines = (out / "q_a.jsonl").read_text(encoding="utf-8").splitlines()
    first = json.loads(lines[1]); first["equivalence_checked"] = True
    lines[1] = json.dumps(first)
    (out / "q_a.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    res = runner.invoke(app, args + ["--force"])
    assert "human-reviewed" in res.output
    assert json.loads((out / "q_a.jsonl").read_text().splitlines()[1])["equivalence_checked"]


def test_write_variants_replaces_atomically(tmp_path):
    p = tmp_path / "v.jsonl"
    write_variants(p, [Variant(question_id="q", kind="en", text="a")])
    write_variants(p, [Variant(question_id="q", kind="en", text="b")])
    assert [v.text for v in read_jsonl(p, Variant)] == ["b"]
    assert not list(tmp_path.glob("*.tmp"))


# ---------------------------------------------------------------------------
# The real data files
# ---------------------------------------------------------------------------

SCHEMES = ROOT / "data" / "schemes"
QUESTIONS = ROOT / "data" / "questions" / "canonical.yaml"


@pytest.fixture(scope="module")
def sheets():
    return load_fact_sheets(SCHEMES)


@pytest.fixture(scope="module")
def questions():
    return load_questions(QUESTIONS)


def test_five_fact_sheets_unverified(sheets):
    assert set(sheets) == {"pm_kisan", "pmjay", "pmmvy", "pmuy", "apy"}
    for s in sheets.values():
        # Only a human flips this, after checking the official source.
        assert s.verified is False and s.verified_by is None and s.verified_on is None
        ids = [c.id for c in s.conditions]
        assert len(ids) == len(set(ids)), s.id
        for c in s.conditions:
            assert c.source_url.startswith("https://"), c.id
            assert c.statement.strip(), c.id


def test_twenty_questions_four_per_scheme(questions, sheets):
    assert len(questions) == 20
    assert len({q.id for q in questions}) == 20
    for scheme in sheets:
        assert sum(q.scheme_id == scheme for q in questions) == 4, scheme
    for q in questions:
        conds = {c.id: c for c in sheets[q.scheme_id].conditions}
        missing = set(q.expected_condition_ids) - set(conds)
        assert not missing, f"{q.id}: unknown conditions {missing}"
        assert any(conds[c].severity is Severity.critical for c in q.expected_condition_ids), q.id


def test_pilot_questions_first_and_unchanged(questions):
    pilot = [p[("en", "question")] for p in parse_pilot(PILOT_FILE.read_text(encoding="utf-8"))]
    assert [q.text_en for q in questions[:4]] == pilot
