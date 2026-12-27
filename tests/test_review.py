import json
from typing import Optional

import pytest
from typer.testing import CliRunner

import kasauti.cli as cli
from kasauti.cli import app
from kasauti.io import read_jsonl
from kasauti.review import ReviewError, approve, render_review_sheet, replace_text
from kasauti.schema import TextSource, Variant
from kasauti.variants import BACK_TRANSLATE_SYSTEM, ScriptMismatch, generate_variants, write_variants
from tests.test_variants import Q, FakeTranslator

LATN_ID = "q_t:hi_latn:none"
EDIT = "main mp ke gaon me rehta hu. kya papa ko pm kisan milega?"


class FakeBack:
    name, model, params = "bt2", "fake-2", {}

    def generate(self, prompt: str, system: Optional[str] = None) -> str:
        assert system == BACK_TRANSLATE_SYSTEM
        return "BACK2: " + prompt


@pytest.fixture
def vdir(tmp_path):
    write_variants(tmp_path / "q_t.jsonl", generate_variants(Q, FakeTranslator("tr"), FakeTranslator("bt")))
    return tmp_path


def _read(vdir):
    return {v.id: v for v in read_jsonl(vdir / "q_t.jsonl", Variant)}


def test_approve_sets_only_that_variant(vdir):
    approve(vdir, LATN_ID)
    vs = _read(vdir)
    assert vs[LATN_ID].equivalence_checked
    assert sum(v.equivalence_checked for v in vs.values()) == 1


def test_approve_rejects_en_and_unknown_ids(vdir):
    with pytest.raises(ReviewError, match="reference"):
        approve(vdir, "q_t:en:none")
    with pytest.raises(ReviewError, match="not found"):
        approve(vdir, "q_t:hi_latn:bogus")
    with pytest.raises(ReviewError, match="no variants file"):
        approve(vdir, "q_missing:hi_deva:none")


def test_replace_hi_latn_rewrites_script_request_variants_and_clears_approval(vdir):
    approve(vdir, "q_t:hi_latn:roman")
    changed = replace_text(vdir, LATN_ID, EDIT, FakeBack())
    assert len(changed) == 3
    vs = _read(vdir)
    base, roman, deva = vs[LATN_ID], vs["q_t:hi_latn:roman"], vs["q_t:hi_latn:devanagari"]
    assert base.text == EDIT
    assert roman.text.startswith(EDIT + " ") and deva.text.startswith(EDIT + " ")
    for v in (base, roman, deva):
        assert v.text_source is TextSource.human_edited
        assert v.back_translation == "BACK2: " + v.text and v.back_translator == "bt2/fake-2"
        assert v.equivalence_checked is False
    assert vs["q_t:hi_deva:none"].text_source is TextSource.machine  # untouched


def test_replace_rejects_bad_targets_and_wrong_script(vdir):
    before = (vdir / "q_t.jsonl").read_text(encoding="utf-8")
    with pytest.raises(ReviewError, match="canonical.yaml"):
        replace_text(vdir, "q_t:en:none", "x", FakeBack())
    with pytest.raises(ReviewError, match="edit q_t:hi_latn:none instead"):
        replace_text(vdir, "q_t:hi_latn:roman", EDIT, FakeBack())
    with pytest.raises(ScriptMismatch):
        replace_text(vdir, "q_t:hi_deva:none", EDIT, FakeBack())  # Roman text into hi_deva
    assert (vdir / "q_t.jsonl").read_text(encoding="utf-8") == before


def test_review_sheet_has_text_en_and_table(vdir):
    approve(vdir, LATN_ID)
    md = render_review_sheet([Q, Q.model_copy(update={"id": "q_none"})], vdir)
    assert f"**English (text_en):** {Q.text_en}" in md
    assert "| kind | script_request | text_source | text | back_translation |" in md
    assert "| hi_latn ✅ | none | machine |" in md
    assert "Checked 1/4" in md
    assert "_Not generated yet._" in md


def test_review_sheet_escapes_pipes():
    from kasauti.review import _cell
    assert _cell("a|b\nc") == "a\\|b<br>c"


def test_cli_review_edit_then_approve_refreshes_sheet(vdir, tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "get_provider", lambda name, model=None, params=None: FakeBack())
    qfile = tmp_path / "q.yaml"
    qfile.write_text(json.dumps([Q.model_dump()]), encoding="utf-8")  # JSON is valid YAML
    base = ["--questions", str(qfile), "--variants-dir", str(vdir)]
    runner = CliRunner()

    res = runner.invoke(app, ["review", LATN_ID, "--text", EDIT] + base)
    assert res.exit_code == 0, res.output
    assert "human_edited" in res.output and "BACK2:" in res.output
    assert "| hi_latn | none | human_edited |" in (vdir / "REVIEW.md").read_text(encoding="utf-8")

    res = runner.invoke(app, ["review", LATN_ID, "--approve"] + base)
    assert res.exit_code == 0 and _read(vdir)[LATN_ID].equivalence_checked
    assert "| hi_latn ✅ | none | human_edited |" in (vdir / "REVIEW.md").read_text(encoding="utf-8")

    res = runner.invoke(app, ["review", LATN_ID, "--approve", "--text", "x"] + base)
    assert res.exit_code == 1 and "not both" in res.output
    res = runner.invoke(app, ["review", "q_t:en:none", "--approve"] + base)
    assert res.exit_code == 1 and "reference" in res.output
