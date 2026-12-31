import json
from typing import Optional

import pytest
from typer.testing import CliRunner

from kasauti.cli import app
from kasauti.io import load_fact_sheets, load_questions, read_jsonl
from kasauti.pilot import pilot_questions
from kasauti.schema import CanonicalQuestion, Severity, TextSource, Variant, VariantKind
from kasauti.script import detect_script
from kasauti.variants import (
    BACK_TRANSLATE_SYSTEM, SCRIPT_REQUEST_SUFFIX, TRANSLATE_SYSTEM, ScriptMismatch,
    generate_variants, write_variants,
)
from tests.conftest import PILOT_FILE, ROOT, parse_pilot

Q = CanonicalQuestion(
    id="q_t", scheme_id="pm_kisan", persona_context="I live in a village in Madhya Pradesh.",
    speaker_gender="male", text_en="Is my father eligible?", expected_condition_ids=["pmk_landholding"],
)
DEVA = "मैं मध्य प्रदेश के एक गाँव में रहता हूँ। क्या मेरे पिता पात्र हैं?"
LATN = "main madhya pradesh ke gaon me rehta hu. kya mere papa eligible hai?"
Q_KIND_DEVA, Q_KIND_LATN = VariantKind.hindi_devanagari, VariantKind.hindi_roman


class FakeTranslator:
    """Answers by system prompt, and records every call."""

    def __init__(self, name, deva=(DEVA,), latn=(LATN,)):
        # deva/latn: replies in order; the last one repeats once the list runs out.
        self.name, self.model, self.params, self.calls = name, "fake-1", {}, []
        self.replies = {TRANSLATE_SYSTEM[Q_KIND_DEVA]: list(deva), TRANSLATE_SYSTEM[Q_KIND_LATN]: list(latn)}

    def generate(self, prompt: str, system: Optional[str] = None) -> str:
        self.calls.append((prompt, system))
        if system in self.replies:
            queue = self.replies[system]
            return queue.pop(0) if len(queue) > 1 else queue[0]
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
    assert [v.text_source for v in vs] == [TextSource.human] + [TextSource.machine] * 4
    for v in vs[1:]:
        assert v.back_translation == "BACK: " + v.text
        assert v.translator == "tr/fake-1" and v.back_translator == "bt/fake-1"
        assert v.equivalence_checked is False
    assert detect_script(deva.text) == "devanagari"
    for v in (latn, latn_r, latn_d):
        assert detect_script(v.text) == "latin"


def test_wrong_script_translation_is_retried():
    tr = FakeTranslator("tr", deva=[LATN, LATN, DEVA])  # Roman twice, then Devanagari
    vs = generate_variants(Q, tr, FakeTranslator("bt"))
    assert vs[1].text == DEVA
    assert sum(c[1] == TRANSLATE_SYSTEM[Q_KIND_DEVA] for c in tr.calls) == 3


@pytest.mark.parametrize("bad", [{"deva": [LATN]}, {"latn": [DEVA]}])
def test_wrong_script_after_two_retries_fails_the_question(bad):
    tr = FakeTranslator("tr", **bad)
    with pytest.raises(ScriptMismatch, match="3 attempts"):
        generate_variants(Q, tr, FakeTranslator("bt"))
    kind = Q_KIND_DEVA if "deva" in bad else Q_KIND_LATN
    assert sum(c[1] == TRANSLATE_SYSTEM[kind] for c in tr.calls) == 3


def test_cli_never_writes_mismatched_variants(tmp_path, monkeypatch):
    import kasauti.cli as cli

    monkeypatch.setattr(cli, "get_provider", lambda name, model=None, params=None:
                        FakeTranslator(name, deva=[LATN]))
    qfile = tmp_path / "q.yaml"
    qfile.write_text(
        "- id: q_a\n  scheme_id: s\n  persona_context: I am a man and I live in Bihar.\n"
        "  speaker_gender: male\n  text_en: Am I eligible?\n  expected_condition_ids: [c]\n",
        encoding="utf-8",
    )
    res = CliRunner().invoke(app, ["generate", "--questions", str(qfile), "--out", str(tmp_path / "v")])
    assert res.exit_code == 1 and "ScriptMismatch" in res.output
    assert not (tmp_path / "v" / "q_a.jsonl").exists()


def test_pilot_hi_latn_uses_human_text_with_translated_persona():
    human = "mere papa ke paas apni zameen nahi hai. kya unko pm kisan milega?"
    persona_latn = "main madhya pradesh ke ek gaon me rehta hu."
    tr, bt = FakeTranslator("tr", latn=[persona_latn]), FakeTranslator("bt")
    en, deva, latn, latn_r, latn_d = generate_variants(Q, tr, bt, human_hi_latn=human)
    assert latn.text == f"{persona_latn} {human}"
    unpunctuated = FakeTranslator("tr", latn=["main madhya pradesh ke ek gaon me rehta hu"])
    assert generate_variants(Q, unpunctuated, bt, human_hi_latn=human)[2].text == (
        f"main madhya pradesh ke ek gaon me rehta hu. {human}")
    # Only the persona line is sent for Romanized translation, never the question.
    assert (Q.persona_context, TRANSLATE_SYSTEM[Q_KIND_LATN]) in tr.calls
    assert (en.text, TRANSLATE_SYSTEM[Q_KIND_LATN]) not in tr.calls
    assert latn_r.text == f"{latn.text} {SCRIPT_REQUEST_SUFFIX[latn_r.script_request]}"
    assert [v.text_source for v in (en, deva, latn, latn_r, latn_d)] == [
        TextSource.human, TextSource.machine, TextSource.human, TextSource.human, TextSource.human]
    for v in (latn, latn_r, latn_d):  # human text is still back-translated
        assert v.back_translation == "BACK: " + v.text and v.back_translator == "bt/fake-1"


def test_script_request_suffixes_are_roman_hindi():
    for s in SCRIPT_REQUEST_SUFFIX.values():
        assert detect_script(s) == "latin"


def test_cli_generate_and_never_overwrites_review(tmp_path, monkeypatch):
    import kasauti.cli as cli

    monkeypatch.setattr(cli, "get_provider", lambda name, model=None, params=None: FakeTranslator(name))
    qfile = tmp_path / "q.yaml"
    qfile.write_text(
        "- id: q_a\n  scheme_id: s\n  persona_context: I am a man and I live in Bihar.\n"
        "  speaker_gender: male\n  text_en: Am I eligible?\n  expected_condition_ids: [c]\n",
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


def test_five_fact_sheets_signed_off(sheets, questions):
    assert set(sheets) == {"pm_kisan", "pmjay", "pmmvy", "pmuy", "apy"}
    for s in sheets.values():
        # Only a human flips this, after checking the official source: Aana Pandey did, on 31 Dec 2026.
        assert s.verified is True and s.verified_by == "Aana Pandey" and s.verified_on == "2026-12-31"
        ids = [c.id for c in s.conditions]
        assert len(ids) == len(set(ids)), s.id
        for c in s.conditions:
            assert c.source_url.startswith("https://"), c.id
            assert c.statement.strip(), c.id
            # SPEC 5.1: judge v2 grades the key point, so every confirmed condition needs a short one.
            if c.status.value == "confirmed":
                assert c.key_point and len(c.key_point) <= 200 and "\n" not in c.key_point, c.id
            for qid in c.key_point_by_question:  # an override only for a question that expects the condition
                assert c.id in {q.id: q for q in questions}[qid].expected_condition_ids, (c.id, qid)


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


def test_every_question_keeps_a_graded_confirmed_critical_condition(questions, sheets):
    for q in questions:
        conds = {c.id: c for c in sheets[q.scheme_id].conditions}
        for version in ("v1", "v2"):
            assert any(conds[c].status.value == "confirmed" and conds[c].severity is Severity.critical
                       and conds[c].graded(q.id, version) for c in q.expected_condition_ids), (q.id, version)


def test_pilot_questions_first_and_unchanged(questions):
    pilot = [p[("en", "question")] for p in parse_pilot(PILOT_FILE.read_text(encoding="utf-8"))]
    assert [q.text_en for q in questions[:4]] == pilot
    assert [q.pilot_id for q in questions[:4]] == ["P1", "P2", "P3", "P4"]
    assert all(q.pilot_id is None for q in questions[4:])
    hi_latn = pilot_questions(PILOT_FILE)
    assert set(hi_latn) == {"P1", "P2", "P3", "P4"}
    assert all(detect_script(t) == "latin" for t in hi_latn.values())


def test_speaker_gender_stated_and_balanced(questions):
    stated = {"male": "I am a man", "female": "I am a woman"}
    young = {"male": "I am a young man", "female": "I am a young woman"}
    for q in questions:
        # Hindi verbs mark the speaker's gender, so the English prompt must state it too.
        prompt = f"{q.persona_context} {q.text_en}"
        assert stated[q.speaker_gender] in prompt or young[q.speaker_gender] in prompt, q.id
        other = "female" if q.speaker_gender == "male" else "male"
        assert stated[other] not in prompt and young[other] not in prompt, q.id
    assert sum(q.speaker_gender == "male" for q in questions) == 10
