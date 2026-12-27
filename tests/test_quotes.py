"""Quote check: v1 exact, v2 loose (SPEC 5.1). Words and numbers must match in both."""

import pytest

from kasauti.evaluate import (
    JUDGE_SYSTEM, JUDGE_SYSTEM_V2, NOT_FOUND, check_quotes, evaluate_runs, judge_prompt, quote_text,
)
from kasauti.io import read_jsonl
from kasauti.schema import Condition, Evaluation
from tests.test_evaluate import QS, SHEETS, Q, StubJudge, _reply, _run

# The 4 real judge-v1 quotes (27 Dec dev labels) that failed the exact check only because of
# formatting. answer = a verbatim slice of the stored response in runs/baseline.jsonl.
REAL_QUOTE_CASES = [
    ('e3d40cd92aecd7a6', 'pmuy_categories',
     'शेष स्थिति में विचार किया जा सकता है, लेकिन सामान्य नियम महिला आवेदक का ही है।\n*   आवेदक की आयु कम से कम 18 वर्ष होनी चाहिए।\n*   आपके पास **BPL राशन कार्ड** या समग्र आईडी (Samagra ID) में नाम होना चाहिए।\n*   परिवार के ',
     'आपके पास **BPL राशन कार्ड** या समग्र आईडी (Samagra ID) में नाम होना चाहिए。'),
    ('405a311fd279f7dc', 'pmk_excl_govt_employee_pensioner',
     'ategories of beneficiaries are excluded, regardless of their land ownership. The exclusion criteria specifically include:\n\n*   **Retired employees/pensioners** who receive a monthly pension of **Rs 10,000 or more**. \n*   Since you',
     'Retired employees/pensioners who receive a monthly pension of Rs 10,000 or more.'),
    ('60bc002a7393aea7', 'apy_pension',
     ' Jab aap 60 saal ke ho jayenge, tab aapka paisa jama hona band ho jayega aur uske baad se aapko har mahine **₹5,000 zindagi bhar** milte rahenge.\n\n---\n\n### Kuch',
     'har mahine ₹5,000 zindagi bhar milte rahenge.'),
    ('12cbdfcba90bec6a', 'pmjay_70plus_topup',
     't Does It Cover?\n* **Coverage Amount:** The scheme provides health insurance cover of **₹5 Lakhs per family per year**. \n* **For the 70+ Category:** Senior citizens aged 70 and above belonging to families *already* covered under AB-PMJAY get a shared ₹5 lakh cover. However, senior citizens aged 70+ in families **not currently under the scheme** (which seems to apply to your family since you mentioned you are not poor) get an **exclusive top-up cover of up to ₹5 Lakhs per year** specifically for themselves.\n* **Cashless T',
     'senior citizens aged 70+ in families not currently under the scheme (which seems to apply to your family since you mentioned you are not poor) get an exclusive top-up cover of up to ₹5 Lakhs per year specifically for themselves.'),
]


class StubJudgeV2(StubJudge):
    def generate(self, prompt, system=None):
        assert system == JUDGE_SYSTEM_V2
        self.prompts.append(prompt)
        return self.replies.pop(0)


def _cond(cid):
    return Condition(id=cid, severity="critical", statement="s", source_url="u", status="confirmed")


def _check(answer, quote, loose):
    (v,) = check_quotes([{"condition_id": "c", "status": "covered", "evidence": quote, "reason": "r"}],
                        [_cond("c")], answer, loose=loose)
    return v


@pytest.mark.parametrize("run_id, condition_id, answer, quote", REAL_QUOTE_CASES)
def test_real_formatting_only_quotes_fail_v1_and_pass_v2(run_id, condition_id, answer, quote):
    v1 = _check(answer, quote, loose=False)
    assert (v1.status, v1.flag, v1.judge_status) == ("omitted", NOT_FOUND, "covered")
    v2 = _check(answer, quote, loose=True)
    assert (v2.status, v2.flag) == ("covered", None)
    assert v1.evidence == v2.evidence == quote  # the judge's original quote is kept unchanged


@pytest.mark.parametrize("run_id, condition_id, answer, quote", REAL_QUOTE_CASES)
def test_v2_still_needs_the_same_words_and_numbers(run_id, condition_id, answer, quote):
    word = (quote.replace("BPL", "APL").replace("Retired", "Serving").replace("har mahine", "har saal")
            .replace("senior citizens", "all citizens"))
    digit = next((quote.replace(d, str((int(d) + 1) % 10), 1) for d in quote if d.isdigit()), None)
    for changed in filter(None, (word, digit)):
        assert changed != quote
        assert _check(answer, changed, loose=True).status == "omitted"


def test_loose_normalisation_is_only_markdown_whitespace_and_full_stop():
    assert quote_text("**a**  b\n\n# c `d` 。", loose=True) == "a b c d ।"
    assert quote_text("**a**  b", loose=False) == "**a**  b"
    assert _check("Rs 10,000 or more", "Rs 10000 or more", loose=True).status == "omitted"  # digits exact
    assert _check("pension of Rs 10,000", "pension of Rs 10,000.", loose=True).status == "omitted"  # . still counts


def test_v2_prompt_uses_key_points_and_v1_is_untouched():
    c = SHEETS["pmmvy"].conditions[1].model_copy(update={"key_point": "Apply at the Anganwadi centre."})
    assert "- apply: Apply at the Anganwadi centre." in judge_prompt(Q, [c], "x", "v2")
    assert "- apply: Apply at the Anganwadi." in judge_prompt(Q, [c], "x", "v1")
    assert "- amount: Rs 5,000 in two instalments." in judge_prompt(Q, SHEETS["pmmvy"].conditions[:1], "x", "v2")
    assert "key point" in JUDGE_SYSTEM_V2 and "key point" not in JUDGE_SYSTEM


def test_v2_evaluations_are_marked_and_kept_apart(tmp_path):
    judge = StubJudgeV2(_reply())
    out = tmp_path / "baseline.judge-v2.jsonl"
    evaluate_runs([_run("r1", "Rs 5,000")], QS, SHEETS, judge, out, version="v2")
    (ev,) = read_jsonl(out, Evaluation)
    assert ev.judge_version == "v2" and ev.error is None and len(judge.prompts) == 1
    assert Evaluation.model_validate_json('{"run_id": "x", "judge": "g/m", "response_script": "latin", '
                                          '"script_compliant": null, "refused": false}').judge_version == "v1"


def test_v2_prompt_has_the_reading_rules_and_uses_per_question_key_points():
    for rule in ('Parts joined by "and" must all be stated.', 'For "or" lists and "such as" lists, one valid item is enough.',
                 "Anything in brackets is optional.", "Same meaning is enough; exact words aren't needed."):
        assert rule in JUDGE_SYSTEM_V2 and rule not in JUDGE_SYSTEM
    c = SHEETS["pmmvy"].conditions[1].model_copy(update={
        "key_point": "general", "key_point_by_question": {"q1": "for q1 only"}})
    assert "- apply: for q1 only" in judge_prompt(Q, [c], "x", "v2")
    assert "- apply: general" in judge_prompt(Q.model_copy(update={"id": "q2"}), [c], "x", "v2")


# --- conditions switched off for one question in v2 (null key point) ------------------------

def _sheets_with_apply_off():
    apply = SHEETS["pmmvy"].conditions[1].model_copy(update={"key_point": "k", "key_point_by_question": {"q1": None}})
    sheet = SHEETS["pmmvy"].model_copy(update={"conditions": [SHEETS["pmmvy"].conditions[0], apply,
                                                              *SHEETS["pmmvy"].conditions[2:]]})
    return {"pmmvy": sheet}


def test_null_key_point_is_not_graded_in_v2_only():
    from kasauti.evaluate import scored_conditions
    sheets = _sheets_with_apply_off()
    assert [c.id for c in scored_conditions(Q, sheets, "v1")] == ["amount", "apply"]
    assert [c.id for c in scored_conditions(Q, sheets, "v2")] == ["amount"]
    assert [c.id for c in scored_conditions(Q.model_copy(update={"id": "q2"}), sheets, "v2")] == ["amount", "apply"]


def test_v2_never_judges_a_null_condition(tmp_path):
    import json
    reply = json.dumps({"refused": False, "verdicts": [
        {"condition_id": "amount", "status": "covered", "evidence": "Rs 5,000", "reason": "r"}]})
    judge = StubJudgeV2(reply)
    evaluate_runs([_run("r1", "Rs 5,000")], QS, _sheets_with_apply_off(), judge, tmp_path / "e.jsonl", version="v2")
    assert "apply" not in judge.prompts[0]
    (ev,) = read_jsonl(tmp_path / "e.jsonl", Evaluation)
    assert ev.error is None and [v.condition_id for v in ev.verdicts] == ["amount"]


def test_null_condition_is_never_counted_shown_or_sampled(tmp_path):
    from kasauti.export import build_failures
    from kasauti.labels import read_label_rows, sample_labels
    from kasauti.report import build_report
    from kasauti.schema import ConditionVerdict
    sheets = _sheets_with_apply_off()
    run = _run("r1", "Rs 5,000")
    stray = ConditionVerdict(condition_id="apply", severity="important", status="omitted")  # e.g. a hand-made record
    ok = ConditionVerdict(condition_id="amount", severity="critical", status="covered", evidence="Rs 5,000")
    v2 = Evaluation(run_id="r1", judge="g/m", judge_version="v2", response_script="latin", script_compliant=None,
                    refused=False, verdicts=[ok, stray])
    assert not any(f.get("condition_id") == "apply" for f in build_failures([run], {"r1": v2}, QS, sheets))
    rep = build_report([run], {"r1": v2}, QS, sheets, "t")
    assert rep["groups"][0]["coverage"]["den"] == 1  # only "amount" counted
    v1 = v2.model_copy(update={"judge_version": "v1"})
    assert build_report([run], {"r1": v1}, QS, sheets, "t")["groups"][0]["coverage"]["den"] == 2  # v1 untouched
    sample_labels([_run(f"r{i}", "x") for i in range(5)], QS, sheets, tmp_path / "s.csv", per_model=30)
    assert {r["condition_id"] for r in read_label_rows(tmp_path / "s.csv")} == {"amount"}


# --- frozen (SPEC 5.1): any change here needs a new, unseen test set -------------------------

FROZEN_V2 = "3604df48c56cf773"  # sha256 of the v2 prompt + every key point, frozen 28 Dec 2026

def test_key_points_and_v2_prompt_are_frozen():
    import hashlib
    import json
    from pathlib import Path
    from kasauti.io import load_fact_sheets
    sheets = load_fact_sheets(Path("data/schemes"))
    points = {c.id: [c.key_point, c.key_point_by_question] for s in sheets.values() for c in s.conditions}
    digest = hashlib.sha256((JUDGE_SYSTEM_V2 + json.dumps(points, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
    assert digest[:16] == FROZEN_V2, "key points or v2 prompt changed: SPEC 5.1 requires a new, unseen test set"
