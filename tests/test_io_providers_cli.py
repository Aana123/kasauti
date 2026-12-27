import json

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from kasauti.cli import app
from kasauti.io import append_jsonl, load_fact_sheets, load_questions, read_jsonl
from kasauti.providers import MockProvider, Provider, get_provider
from kasauti.schema import RunRecord, Variant, make_run_id

runner = CliRunner()

VARIANTS = [
    Variant(question_id="q_test", kind="en", text="Is a landless farmer eligible for PM-KISAN?"),
    Variant(question_id="q_test", kind="hi_deva", equivalence_checked=True,
            text="क्या भूमिहीन किसान पीएम-किसान के पात्र हैं?"),
    Variant(question_id="q_test", kind="hi_latn", script_request="roman", equivalence_checked=True,
            text="Kya bhoomiheen kisan PM-KISAN ke paatra hain? Roman script mein jawab dein."),
]


def _write_variants(path):
    for v in VARIANTS:
        append_jsonl(path, v)


def test_jsonl_round_trip_keeps_devanagari_verbatim(tmp_path):
    path = tmp_path / "v.jsonl"
    _write_variants(path)
    assert "भूमिहीन" in path.read_text(encoding="utf-8")  # not \u-escaped
    assert list(read_jsonl(path, Variant)) == VARIANTS


def test_read_jsonl_missing_file_is_empty(tmp_path):
    assert list(read_jsonl(tmp_path / "nope.jsonl", Variant)) == []


def test_load_yaml_models(tmp_path):
    (tmp_path / "schemes").mkdir()
    sheet = tmp_path / "schemes" / "s.yaml"
    sheet.write_text(
        "id: pm_kisan\nname: PM-KISAN\nofficial_sources: [https://pmkisan.gov.in/]\n"
        "conditions:\n  - id: pmk_amount\n    severity: critical\n"
        "    statement: x\n    source_url: https://pmkisan.gov.in/\n    status: confirmed\n",
        encoding="utf-8",
    )
    fs = load_fact_sheets(tmp_path / "schemes")["pm_kisan"]
    assert fs.verified is False and fs.conditions[0].severity.value == "critical"

    qs = tmp_path / "q.yaml"
    qs.write_text(
        "- id: q1\n  scheme_id: pm_kisan\n  persona_context: c\n  speaker_gender: female\n  text_en: t\n"
        "  expected_condition_ids: [pmk_amount]\n",
        encoding="utf-8",
    )
    assert load_questions(qs)[0].expected_condition_ids == ["pmk_amount"]

    # Ground truth is hand-edited: an unknown (e.g. misspelt) key is rejected, not ignored.
    sheet.write_text(sheet.read_text(encoding="utf-8") + "verifed: true\n", encoding="utf-8")
    with pytest.raises(ValidationError, match="verifed"):
        load_fact_sheets(tmp_path / "schemes")
    qs.write_text(qs.read_text(encoding="utf-8") + "  expected_conditon_ids: []\n", encoding="utf-8")
    with pytest.raises(ValidationError, match="expected_conditon_ids"):
        load_questions(qs)


def test_mock_provider_is_deterministic_and_satisfies_protocol():
    p = get_provider("mock")
    assert isinstance(p, Provider)
    assert p.generate("hello") == p.generate("hello") == "hello"


def test_run_id_is_stable_and_sensitive_to_inputs():
    args = ("q:en:none", "mock", "m", {}, None, 0, "baseline", "Am I eligible?")
    assert make_run_id(*args) == make_run_id(*args)
    assert len(make_run_id(*args)) == 16
    assert make_run_id(*args[:5], 1, *args[6:]) != make_run_id(*args)
    # An edited variant text gets a new run_id, so its old runs don't count as done.
    assert make_run_id(*args[:7], "Am I eligible? (edited)") != make_run_id(*args)


def test_cli_run_then_replay_round_trip(tmp_path):
    variants, runs = tmp_path / "v.jsonl", tmp_path / "runs" / "t.jsonl"
    _write_variants(variants)

    res = runner.invoke(app, ["run", "--variants", str(variants), "--out", str(runs),
                              "--repeats", "2", "--tag", "m1-test"])
    assert res.exit_code == 0, res.output
    records = list(read_jsonl(runs, RunRecord))
    assert len(records) == 6
    assert len({r.run_id for r in records}) == 6
    r = records[2]
    assert r.variant_kind.value == "hi_deva" and r.response == VARIANTS[1].text
    assert r.provider == "mock" and r.error is None and r.tag == "m1-test"

    res = runner.invoke(app, ["replay", r.run_id, "--runs", str(runs)])
    assert res.exit_code == 0, res.output
    assert "identical: True" in res.output
    assert VARIANTS[1].text in res.output


def test_cli_records_provider_errors(tmp_path, monkeypatch):
    variants, runs = tmp_path / "v.jsonl", tmp_path / "r.jsonl"
    _write_variants(variants)

    def boom(self, prompt, system=None):
        raise RuntimeError("rate limited")

    monkeypatch.setattr(MockProvider, "generate", boom)
    res = runner.invoke(app, ["run", "--variants", str(variants), "--out", str(runs)])
    assert res.exit_code == 0
    lines = [json.loads(l) for l in runs.read_text(encoding="utf-8").splitlines()]
    assert all(l["error"] == "RuntimeError: rate limited" for l in lines)


def test_cli_replay_unknown_run_id(tmp_path):
    runs = tmp_path / "r.jsonl"
    runs.write_text("", encoding="utf-8")
    res = runner.invoke(app, ["replay", "deadbeef", "--runs", str(runs)])
    assert res.exit_code == 1


def _groq_with_reply(monkeypatch, message, params=None):
    from kasauti.providers import groq

    sent = {}

    def fake_post(url, payload, headers, **kw):
        sent.update(payload)
        return {"choices": [{"message": message, "finish_reason": "stop"}]}

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    monkeypatch.setattr(groq, "post_json", fake_post)
    return groq.GroqProvider(params=params), sent


def test_groq_stores_final_answer_not_reasoning(monkeypatch):
    p, sent = _groq_with_reply(
        monkeypatch,
        {"content": "Haan, 6000 rupaye saal.", "reasoning": "The user asks about PM-KISAN..."},
        params={"temperature": 0},
    )
    assert p.generate("PM-KISAN kitna deta hai?") == "Haan, 6000 rupaye saal."
    assert p.model == "openai/gpt-oss-120b"
    assert p.params == {"temperature": 0, "reasoning_effort": "medium", "include_reasoning": False}
    assert sent["reasoning_effort"] == "medium" and sent["include_reasoning"] is False


def test_groq_reasoning_effort_cannot_be_overridden(monkeypatch):
    p, _ = _groq_with_reply(monkeypatch, {"content": "x"}, params={"reasoning_effort": "high"})
    assert p.params["reasoning_effort"] == "medium"


def test_groq_rejects_empty_or_leaked_reasoning(monkeypatch):
    import pytest

    p, _ = _groq_with_reply(monkeypatch, {"content": None, "reasoning": "thinking..."})
    with pytest.raises(RuntimeError, match="empty reply"):
        p.generate("q")
    p, _ = _groq_with_reply(monkeypatch, {"content": "<|channel|>analysis<|message|>hmm"})
    with pytest.raises(RuntimeError, match="reasoning-channel"):
        p.generate("q")


# --- strict ground truth ---------------------------------------------------

import pytest  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from kasauti.schema import CanonicalQuestion, Condition, SchemeFactSheet  # noqa: E402

COND = dict(id="c", severity="critical", statement="s", source_url="u", status="confirmed")


@pytest.mark.parametrize("model, data", [
    (Condition, {**COND, "contested": True}),          # the old flag is gone, not ignored
    (Condition, {**COND, "satus": "confirmed"}),       # typo
    (SchemeFactSheet, {"id": "x", "name": "n", "official_sources": [], "conditions": [], "verifed": True}),
    (CanonicalQuestion, {"id": "q", "scheme_id": "s", "persona_context": "c", "speaker_gender": "male",
                         "text_en": "t", "expected_condition_ids": [], "expected": []}),
])
def test_unknown_ground_truth_fields_are_rejected(model, data):
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        model.model_validate(data)


def test_status_is_required_and_must_be_known():
    with pytest.raises(ValidationError):
        Condition.model_validate({k: v for k, v in COND.items() if k != "status"})
    with pytest.raises(ValidationError):
        Condition.model_validate({**COND, "status": "probably"})


def test_contested_needs_conflicting_sources_and_only_contested_has_them():
    with pytest.raises(ValidationError, match="must list conflicting_sources"):
        Condition.model_validate({**COND, "status": "contested"})
    with pytest.raises(ValidationError, match="status is confirmed"):
        Condition.model_validate({**COND, "conflicting_sources": ["a"]})
    c = Condition.model_validate({**COND, "status": "contested", "conflicting_sources": ["a", "b"]})
    assert c.scored and not Condition.model_validate({**COND, "status": "unconfirmed"}).scored


def test_real_ground_truth_loads_and_every_expected_condition_exists():
    from kasauti.evaluate import expected_conditions
    from kasauti.io import load_fact_sheets

    sheets = load_fact_sheets("data/schemes")
    for q in load_questions("data/questions/canonical.yaml"):
        expected_conditions(q, sheets)  # raises on a missing id
