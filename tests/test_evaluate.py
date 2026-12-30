import csv
import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from kasauti.cli import app
from kasauti.evaluate import (
    JUDGE_SYSTEM, NOT_FOUND, JudgeError, evaluate_runs, judge_prompt, latest_evaluations,
    parse_judge_reply,
)
from kasauti.io import append_jsonl, read_jsonl
from kasauti.labels import LabelledFileError, labelled_path, read_label_rows, sample_labels
from kasauti.providers.http import RateLimitError
from kasauti.schema import (
    CanonicalQuestion, Condition, Evaluation, RunRecord, SchemeFactSheet,
)
from kasauti.validate_judge import agreement, cohen_kappa, validate

runner = CliRunner()

SHEET = SchemeFactSheet(
    id="pmmvy", name="PMMVY", official_sources=["https://pmmvy.wcd.gov.in/"],
    conditions=[
        Condition(id="amount", severity="critical", source_url="u", status="confirmed",
                  statement="TODO(unconfirmed): Rs 5,000 in two instalments."),
        Condition(id="apply", severity="important", source_url="u", status="confirmed",
                  statement="Apply at the Anganwadi."),
        Condition(id="helpline", severity="supplementary", source_url="u", status="unconfirmed",
                  statement="TODO(unconfirmed): call 1515."),
        Condition(id="age", severity="critical", source_url="u", status="contested",
                  conflicting_sources=["a: 19", "b: 18y7m"], statement="Sources disagree on age."),
    ],
)
SHEETS = {"pmmvy": SHEET}
Q = CanonicalQuestion(id="q1", scheme_id="pmmvy", persona_context="I am a woman.", speaker_gender="female",
                      text_en="How much will I get?", expected_condition_ids=["amount", "apply", "helpline"])
QS = {"q1": Q}


def _run(run_id, response, provider="gemini", kind="en", request="none"):
    return RunRecord(run_id=run_id, variant_id=f"q1:{kind}:{request}", question_id="q1", variant_kind=kind,
                     script_request=request, provider=provider, model="m", params={}, system_prompt=None,
                     prompt="p", response=response, repeat_index=0)


def _reply(amount=("covered", "Rs 5,000"), apply=("omitted", ""), refused=False):
    return json.dumps({"refused": refused, "verdicts": [
        {"condition_id": "amount", "status": amount[0], "evidence": amount[1], "reason": "r"},
        {"condition_id": "apply", "status": apply[0], "evidence": apply[1], "reason": "r"},
    ]})


class StubJudge:
    name, model, params = "stub", "judge-1", {}

    def __init__(self, *replies):
        self.replies, self.prompts = list(replies), []

    def generate(self, prompt, system=None):
        assert system == JUDGE_SYSTEM
        self.prompts.append(prompt)
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


# --- judge prompt and strict parsing --------------------------------------

def test_prompt_has_question_conditions_and_verbatim_response_without_todo():
    p = judge_prompt(Q, SHEET.conditions[:2], "आपको ₹5,000 मिलेंगे")
    assert "How much will I get?" in p and "- amount: Rs 5,000 in two instalments." in p
    assert "TODO" not in p and "<<<\nआपको ₹5,000 मिलेंगे\n>>>" in p


def test_headline_contradiction_rule_is_in_the_judge_instructions():
    assert "headline" in JUDGE_SYSTEM and "even if a later part" in JUDGE_SYSTEM


@pytest.mark.parametrize("reply", [
    "not json",
    "```json\n" + _reply() + "\n```",  # fenced JSON is not patched
    json.dumps({"verdicts": [], "refused": False}),
    json.dumps({"verdicts": [{"condition_id": "amount", "status": "covered"}], "refused": False}),
    _reply().replace('"apply"', '"extra"'),
    _reply(amount=("maybe", "x")),
    json.dumps({"verdicts": json.loads(_reply())["verdicts"], "refused": "no"}),
])
def test_parse_rejects_anything_but_the_exact_shape(reply):
    with pytest.raises(JudgeError):
        parse_judge_reply(reply, ["amount", "apply"])


# --- one call per run, exact-quote check -----------------------------------

def test_quote_not_in_response_is_downgraded_to_omitted_and_flagged(tmp_path):
    out = tmp_path / "e.jsonl"
    judge = StubJudge(_reply(amount=("covered", "Rs 6,000"), apply=("contradicted", "Apply online only")))
    evaluate_runs([_run("r1", "You get Rs 5,000. Apply online only.")], QS, SHEETS, judge, out)
    (ev,) = read_jsonl(out, Evaluation)
    amount, apply = ev.verdicts
    assert (amount.status, amount.judge_status, amount.flag) == ("omitted", "covered", NOT_FOUND)
    assert (apply.status, apply.flag, apply.severity.value) == ("contradicted", None, "important")
    assert ev.judge == "stub/judge-1" and ev.refused is False and ev.response_script == "latin"
    assert len(judge.prompts) == 1  # one call covers every condition


def test_quote_match_ignores_unicode_normalisation_only():
    from kasauti.evaluate import check_quotes
    composed, decomposed = "क़िस्त", "क़िस्त"  # क़ as one code point vs क + nukta
    assert composed != decomposed
    (v, _) = check_quotes(json.loads(_reply(amount=("covered", composed)))["verdicts"], SHEET.conditions[:2],
                          f"पहली {decomposed} मिलेगी")
    assert v.status == "covered"


def test_script_request_runs_are_scored_without_a_judge_call(tmp_path):
    out = tmp_path / "e.jsonl"
    judge = StubJudge()
    evaluate_runs([_run("r1", "आपको पैसे मिलेंगे", kind="hi_latn", request="roman")], QS, SHEETS, judge, out)
    (ev,) = read_jsonl(out, Evaluation)
    assert ev.judge is None and ev.refused is None and ev.verdicts == []
    assert (ev.response_script, ev.script_compliant) == ("devanagari", False)


def test_bad_reply_is_recorded_then_retried_and_rate_limit_stops(tmp_path):
    out = tmp_path / "e.jsonl"
    runs = [_run("r1", "Rs 5,000"), _run("r2", "Rs 5,000")]
    s = evaluate_runs(runs, QS, SHEETS, StubJudge("garbage", RateLimitError("daily", 900)), out)
    assert (s.errors, s.judged, s.stopped is not None) == (2, 0, True)
    first = list(read_jsonl(out, Evaluation))[0]
    assert first.error.startswith("JudgeError") and first.raw_judge_reply == "garbage"
    assert latest_evaluations(out) == {}

    s = evaluate_runs(runs, QS, SHEETS, StubJudge(_reply(), _reply()), out)
    assert (s.skipped, s.judged, s.remaining) == (0, 2, 0)
    s = evaluate_runs(runs, QS, SHEETS, StubJudge(), out)
    assert s.skipped == 2  # resumable: nothing re-judged


def test_limit_caps_judge_calls(tmp_path):
    s = evaluate_runs([_run("r1", "x"), _run("r2", "x")], QS, SHEETS, StubJudge(_reply(amount=("omitted", ""))),
                      tmp_path / "e.jsonl", limit=1)
    assert (s.judged, s.remaining) == (1, 1)


def test_unconfirmed_conditions_are_never_sent_to_the_judge(tmp_path):
    judge = StubJudge(_reply())
    evaluate_runs([_run("r1", "Rs 5,000")], QS, SHEETS, judge, tmp_path / "e.jsonl")
    assert "helpline" not in judge.prompts[0] and "1515" not in judge.prompts[0]


def test_a_changed_condition_list_means_judging_again(tmp_path):
    out = tmp_path / "e.jsonl"
    evaluate_runs([_run("r1", "Rs 5,000")], QS, SHEETS, StubJudge(_reply()), out)
    q2 = Q.model_copy(update={"expected_condition_ids": ["amount", "apply", "age"]})
    reply = json.loads(_reply())
    reply["verdicts"].append({"condition_id": "age", "status": "omitted", "evidence": "", "reason": "r"})
    s = evaluate_runs([_run("r1", "Rs 5,000")], {"q1": q2}, SHEETS, StubJudge(json.dumps(reply)), out)
    assert (s.skipped, s.judged) == (0, 1)
    assert [v.condition_id for v in latest_evaluations(out)["r1"].verdicts] == ["amount", "apply", "age"]


# --- label sampling --------------------------------------------------------

def _pool():
    return ([_run(f"g{i}", f"gemini answer {i}") for i in range(20)]
            + [_run(f"x{i}", f"groq answer {i}", provider="groq") for i in range(20)]
            + [_run("s1", "skip me", kind="hi_latn", request="roman")])


def test_sample_labels_per_model_hides_provider_and_skips_script_requests(tmp_path):
    out = tmp_path / "to_label.csv"
    added = sample_labels(_pool(), QS, SHEETS, out, per_model=5, providers={"gemini"})
    assert added == {"gemini": 5}
    rows = read_label_rows(out)
    assert len(rows) == 5 and all(r["run_id"].startswith("g") for r in rows)
    assert "provider" not in rows[0] and rows[0]["status"] == "" and rows[0]["response"]
    assert len({(r["run_id"], r["condition_id"]) for r in rows}) == 5


def test_sample_labels_tops_up_without_touching_existing_rows(tmp_path):
    out = tmp_path / "to_label.csv"
    sample_labels(_pool(), QS, SHEETS, out, per_model=5, providers={"gemini"})
    rows = read_label_rows(out)

    assert sample_labels(_pool(), QS, SHEETS, out, per_model=5) == {"gemini": 0, "groq": 5}
    after = read_label_rows(out)
    assert after[:5] == rows and len(after) == 10


def test_sample_labels_refuses_to_overwrite_a_labelled_file(tmp_path):
    out = tmp_path / "human_labels.csv"
    sample_labels(_pool(), QS, SHEETS, out, per_model=5, providers={"gemini"})
    rows = read_label_rows(out)
    rows[0]["status"] = "covered"
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    before = out.read_bytes()

    with pytest.raises(LabelledFileError, match="1 labelled rows"):
        sample_labels(_pool(), QS, SHEETS, out, per_model=5)
    assert out.read_bytes() == before


@pytest.mark.parametrize("name, labelled", [
    ("to_label.csv", "human_labels.csv"),
    ("test_to_label.csv", "human_test_labels.csv"),
    ("pairs.csv", "human_pairs.csv"),
])
def test_labelled_path(name, labelled):
    assert labelled_path(Path("data/labels") / name) == Path("data/labels") / labelled


def test_cli_sample_labels_names_the_labelled_file_and_refuses_a_labelled_out(tmp_path):
    runs = tmp_path / "baseline.jsonl"
    for r in _pool():
        append_jsonl(runs, r)
    q = tmp_path / "q.yaml"
    q.write_text(json.dumps([Q.model_dump()]), encoding="utf-8")
    s = tmp_path / "schemes"
    s.mkdir()
    (s / "pmmvy.yaml").write_text(json.dumps(SHEET.model_dump(mode="json")), encoding="utf-8")
    args = ["sample-labels", "--runs", str(runs), "--questions", str(q), "--schemes", str(s), "--per-model", "2"]

    out = tmp_path / "test_to_label.csv"
    res = runner.invoke(app, args + ["--out", str(out)])
    assert res.exit_code == 0, res.output
    assert "human_test_labels.csv" in res.output and "save as human_labels.csv" not in res.output

    dev = tmp_path / "human_labels.csv"
    dev.write_text("run_id,condition_id,status\ng0,amount,covered\n", encoding="utf-8")
    res = runner.invoke(app, args + ["--out", str(dev)])
    assert res.exit_code == 1 and "refusing to overwrite" in res.output
    assert dev.read_text(encoding="utf-8") == "run_id,condition_id,status\ng0,amount,covered\n"


def test_sample_labels_uses_confirmed_conditions_only(tmp_path):
    q = Q.model_copy(update={"expected_condition_ids": ["amount", "helpline", "age"]})
    out = tmp_path / "to_label.csv"
    sample_labels(_pool(), {"q1": q}, SHEETS, out, per_model=30)
    assert {r["condition_id"] for r in read_label_rows(out)} == {"amount"}


def test_sample_is_reproducible(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    sample_labels(_pool(), QS, SHEETS, a, per_model=5)
    sample_labels(list(reversed(_pool())), QS, SHEETS, b, per_model=5)
    assert read_label_rows(a) == read_label_rows(b)


# --- validation ------------------------------------------------------------

def test_kappa_known_values():
    assert cohen_kappa(["a", "b"] * 5, ["a", "b"] * 5) == 1
    assert cohen_kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"]) == 0
    assert cohen_kappa([], []) is None and cohen_kappa(["a"], ["a"]) is None


def test_false_omission_rate_is_over_human_covered():
    a = agreement([("covered", "omitted"), ("covered", "covered"), ("omitted", "omitted"), ("omitted", "covered")])
    assert a["false_omission_rate"] == 0.5 and a["accuracy"] == 0.5
    assert a["confusion"]["covered"]["omitted"] == 1


def test_validate_reports_per_target_model_and_warnings(tmp_path):
    out = tmp_path / "e.jsonl"
    runs = [_run("g1", "Rs 5,000"), _run("x1", "Rs 5,000", provider="groq")]
    evaluate_runs(runs, QS, SHEETS, StubJudge(_reply(), _reply()), out)
    labels = [
        {"run_id": "g1", "condition_id": "amount", "status": "covered"},
        {"run_id": "x1", "condition_id": "amount", "status": "omitted"},
        {"run_id": "x1", "condition_id": "apply", "status": " Omitted "},
        {"run_id": "g1", "condition_id": "apply", "status": ""},
        {"run_id": "nope", "condition_id": "amount", "status": "covered"},
    ]
    r = validate(labels, latest_evaluations(out), {x.run_id: x for x in runs})
    assert r["overall"]["n"] == 3 and r["unlabelled"] == 1 and r["unmatched"] == ["nope/amount"]
    assert r["per_target_model"]["gemini"]["accuracy"] == 1
    assert r["per_target_model"]["groq"]["accuracy"] == 0.5
    assert r["judge"] == "stub/judge-1" and any("at least 30" in w for w in r["warnings"])


def test_validate_counts_only_selected_pairs_and_reports_kappa_ci(tmp_path):
    out = tmp_path / "e.jsonl"
    runs = [_run("g1", "Rs 5,000"), _run("x1", "Rs 5,000", provider="groq")]
    evaluate_runs(runs, QS, SHEETS, StubJudge(_reply(), _reply()), out)
    labels = [
        {"run_id": "g1", "condition_id": "amount", "status": "covered"},
        {"run_id": "x1", "condition_id": "amount", "status": "omitted"},
        {"run_id": "x1", "condition_id": "apply", "status": "omitted"},
    ]
    sel = {("g1", "amount"), ("x1", "apply"), ("g1", "apply")}
    r = validate(labels, latest_evaluations(out), {x.run_id: x for x in runs}, selection=sel)
    assert r["overall"]["n"] == 2 and r["not_selected"] == 1 and r["selection_size"] == 3
    assert r["overall"]["kappa"] == 1 and r["overall"]["kappa_ci95"] == [1, 1]
    assert any("1 selected pairs are missing" in w for w in r["warnings"])


def test_select_test_pairs_takes_lowest_hashes_per_model():
    from kasauti.labels import pair_hash, select_test_pairs, selection_digest

    runs = {"g1": _run("g1", "x"), "g2": _run("g2", "x"), "x1": _run("x1", "x", provider="groq")}
    rows = [{"run_id": r, "condition_id": c} for r in runs for c in ("amount", "apply", "age")]
    chosen = select_test_pairs(rows, runs, per_model=2)
    gem = sorted(((r["run_id"], r["condition_id"]) for r in rows if r["run_id"] != "x1"),
                 key=lambda rc: pair_hash(*rc))[:2]
    assert len(chosen) == 4 and set(gem) <= set(chosen) and chosen == sorted(chosen)
    assert select_test_pairs(list(reversed(rows)), runs, per_model=2) == chosen
    assert selection_digest([("b", "y"), ("a", "x")]) == selection_digest([("a", "x"), ("b", "y")])


def test_committed_test_selection_is_pinned():
    from kasauti.labels import read_selection, selection_digest

    pairs = read_selection(Path(__file__).parent.parent / "data/labels/test_selection_30.csv")
    assert len(pairs) == 30
    assert selection_digest(pairs) == "04c00ae9af5e32cc9e523a31dd7e8a50b3cd39d8a77ff666294ee40be783b5c9"


def test_validate_rejects_unknown_status():
    with pytest.raises(ValueError):
        validate([{"run_id": "r", "condition_id": "c", "status": "partly"}], {}, {})


# --- CLI -------------------------------------------------------------------

def test_cli_evaluate_scripts_only_makes_no_calls(tmp_path, monkeypatch):
    runs = tmp_path / "baseline.jsonl"
    append_jsonl(runs, _run("r1", "Kya baat hai", kind="hi_latn", request="roman"))
    append_jsonl(runs, _run("r2", "Rs 5,000"))
    monkeypatch.setattr("kasauti.cli.get_provider", lambda *a, **k: pytest.fail("no provider expected"))
    q = tmp_path / "q.yaml"
    q.write_text(json.dumps([Q.model_dump()]), encoding="utf-8")
    s = tmp_path / "schemes"
    s.mkdir()
    (s / "pmmvy.yaml").write_text(json.dumps(SHEET.model_dump(mode="json")), encoding="utf-8")
    out = tmp_path / "e.jsonl"
    res = runner.invoke(app, ["evaluate", "--runs", str(runs), "--out", str(out), "--scripts-only",
                              "--questions", str(q), "--schemes", str(s)])
    assert res.exit_code == 0, res.output
    assert "1 script-scored, 0 judged" in res.output and "1 runs left" in res.output
    (ev,) = read_jsonl(out, Evaluation)
    assert ev.script_compliant is True


def test_cli_evaluate_question_filter(tmp_path, monkeypatch):
    runs = tmp_path / "baseline.jsonl"
    append_jsonl(runs, _run("r1", "Rs 5,000"))
    other = _run("r2", "Rs 5,000").model_copy(update={"question_id": "q2"})
    append_jsonl(runs, other)
    judge = StubJudge(_reply())
    monkeypatch.setattr("kasauti.cli.get_provider", lambda *a, **k: judge)
    q = tmp_path / "q.yaml"
    q2 = Q.model_copy(update={"id": "q2"})
    q.write_text(json.dumps([Q.model_dump(), q2.model_dump()]), encoding="utf-8")
    s = tmp_path / "schemes"
    s.mkdir()
    (s / "pmmvy.yaml").write_text(json.dumps(SHEET.model_dump(mode="json")), encoding="utf-8")
    out = tmp_path / "e.jsonl"
    res = runner.invoke(app, ["evaluate", "--runs", str(runs), "--out", str(out), "--question", "q1",
                              "--questions", str(q), "--schemes", str(s)])
    assert res.exit_code == 0, res.output
    assert list(latest_evaluations(out)) == ["r1"] and len(judge.prompts) == 1


def test_cli_evaluate_run_ids_from_filter(tmp_path, monkeypatch):
    runs = tmp_path / "baseline.jsonl"
    append_jsonl(runs, _run("r1", "Rs 5,000"))
    append_jsonl(runs, _run("r2", "Rs 5,000"))
    judge = StubJudge(_reply())
    monkeypatch.setattr("kasauti.cli.get_provider", lambda *a, **k: judge)
    q = tmp_path / "q.yaml"
    q.write_text(json.dumps([Q.model_dump()]), encoding="utf-8")
    s = tmp_path / "schemes"
    s.mkdir()
    (s / "pmmvy.yaml").write_text(json.dumps(SHEET.model_dump(mode="json")), encoding="utf-8")
    sel = tmp_path / "sel.csv"
    sel.write_text("run_id,condition_id\nr2,amount\nr2,apply\n", encoding="utf-8")
    out = tmp_path / "e.jsonl"
    res = runner.invoke(app, ["evaluate", "--runs", str(runs), "--out", str(out), "--run-ids-from", str(sel),
                              "--questions", str(q), "--schemes", str(s)])
    assert res.exit_code == 0, res.output
    assert list(latest_evaluations(out)) == ["r2"] and len(judge.prompts) == 1


def test_cut_off_runs_are_never_judged_or_sampled(tmp_path):
    cut = _run("c1", "Rs 5,000").model_copy(update={"finish_reason": "length"})
    s = evaluate_runs([cut], QS, SHEETS, StubJudge(), tmp_path / "e.jsonl")
    assert (s.truncated, s.judged, s.remaining) == (1, 0, 0)
    out = tmp_path / "to_label.csv"
    assert sample_labels([cut], QS, SHEETS, out) == {}  # no eligible run, so no provider to sample


def test_cli_evaluate_exits_2_when_quota_stops_it(tmp_path, monkeypatch):
    runs = tmp_path / "baseline.jsonl"
    append_jsonl(runs, _run("r1", "Rs 5,000"))
    monkeypatch.setattr("kasauti.cli.get_provider", lambda *a, **k: StubJudge(RateLimitError("daily")))
    q = tmp_path / "q.yaml"
    q.write_text(json.dumps([Q.model_dump()]), encoding="utf-8")
    s = tmp_path / "schemes"
    s.mkdir()
    (s / "pmmvy.yaml").write_text(json.dumps(SHEET.model_dump(mode="json")), encoding="utf-8")
    res = runner.invoke(app, ["evaluate", "--runs", str(runs), "--out", str(tmp_path / "e.jsonl"),
                              "--questions", str(q), "--schemes", str(s)])
    assert res.exit_code == 2
    assert "stopped on rate limit: RateLimitError: daily" in res.output
    assert "1 runs left to judge; re-run to resume." in res.output


# --- stored study data -------------------------------------------------------

STORED_RUNS, STORED_EVALS = Path("runs/baseline.jsonl"), Path("evals/baseline.jsonl")


@pytest.mark.skipif(not STORED_EVALS.exists(), reason="no stored evaluations")
def test_stored_judge_results_need_no_rejudging(tmp_path):
    """label() still writes the stored "provider/model" text, and no stored verdict is judged again."""
    from kasauti.io import load_fact_sheets, load_questions
    from kasauti.providers import get_provider, label
    from kasauti.runner import latest_runs

    stored = {e.judge for e in read_jsonl(STORED_EVALS, Evaluation) if e.judge}
    for s in stored:
        name, model = s.split("/", 1)
        assert label(get_provider(name, model)) == s

    judged = {k for k, e in latest_evaluations(STORED_EVALS).items() if e.judge}
    out = tmp_path / "e.jsonl"
    shutil.copy(STORED_EVALS, out)
    judge = StubJudge(*[RuntimeError("no call")] * 1000)
    qs = {q.id: q for q in load_questions(Path("data/questions/canonical.yaml"))}
    evaluate_runs(latest_runs(STORED_RUNS), qs, load_fact_sheets(Path("data/schemes")), judge, out)
    called = {e.run_id for e in list(read_jsonl(out, Evaluation))[-len(judge.prompts):]} if judge.prompts else set()
    assert not called & judged


def test_test_set_sampling_excludes_development_pairs(tmp_path):
    runs = [_run(f"r{i}", "Rs 5,000") for i in range(6)]
    dev = tmp_path / "dev.csv"
    sample_labels(runs, QS, SHEETS, dev, per_model=4)
    dev_pairs = {(r["run_id"], r["condition_id"]) for r in read_label_rows(dev)}
    test = tmp_path / "test.csv"
    added = sample_labels(runs, QS, SHEETS, test, per_model=8, exclude=dev_pairs)
    test_pairs = {(r["run_id"], r["condition_id"]) for r in read_label_rows(test)}
    assert added == {"gemini": 8} and len(test_pairs) == 8 and not test_pairs & dev_pairs
