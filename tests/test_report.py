import json

from typer.testing import CliRunner

from kasauti.cli import app
from kasauti.io import append_jsonl
from kasauti.report import bootstrap, build_report, compare, mean, ratio_of_sums, summary_table
from kasauti.schema import (
    CanonicalQuestion, Condition, ConditionVerdict, Evaluation, RunRecord, SchemeFactSheet,
)

runner = CliRunner()

SHEET = SchemeFactSheet(id="s", name="S", official_sources=["u"], conditions=[
    Condition(id="crit", severity="critical", statement="x", source_url="u", status="confirmed"),
    Condition(id="imp", severity="important", statement="y", source_url="u", status="confirmed"),
    Condition(id="disputed", severity="critical", statement="z", source_url="u", status="contested",
              conflicting_sources=["a", "b"]),
    Condition(id="unknown", severity="critical", statement="w", source_url="u", status="unconfirmed"),
])
SHEETS = {"s": SHEET}
QS = {f"q{i}": CanonicalQuestion(id=f"q{i}", scheme_id="s", persona_context="c", speaker_gender="male",
                                 text_en="t", expected_condition_ids=["crit", "imp", "disputed"])
      for i in range(4)}
SEV = {"crit": "critical", "imp": "important", "disputed": "critical", "unknown": "critical"}


def _run(rid, q, kind="en", request="none", provider="gemini", response="answer", finish="STOP"):
    return RunRecord(run_id=rid, variant_id=f"{q}:{kind}:{request}", question_id=q, variant_kind=kind,
                     script_request=request, provider=provider, model="m", params={}, system_prompt=None,
                     prompt="p", response=response, repeat_index=0, finish_reason=finish)


def _eval(rid, crit, imp="covered", disputed="omitted", refused=False, unknown=None):
    st = {"crit": crit, "imp": imp, "disputed": disputed, **({"unknown": unknown} if unknown else {})}
    return Evaluation(run_id=rid, judge="gemini/j", response_script="latin", script_compliant=None,
                      refused=refused, verdicts=[
                          ConditionVerdict(condition_id=c, severity=SEV[c], status=s,
                                           evidence="answer" if s != "omitted" else None)
                          for c, s in st.items()])


def _fixture():
    """en always covers crit; hi_latn omits it on q0, q1 and contradicts on q2; q3 equal."""
    runs, evals = [], {}
    for i in range(4):
        q = f"q{i}"
        for kind, crit in [("en", "covered"), ("hi_latn", ["omitted", "omitted", "contradicted", "covered"][i])]:
            rid = f"{q}-{kind}"
            runs.append(_run(rid, q, kind))
            evals[rid] = _eval(rid, crit, refused=(kind == "hi_latn" and i == 0))
    runs.append(_run("cut", "q0", "en", finish="MAX_TOKENS"))
    evals["cut"] = _eval("cut", "omitted", imp="omitted")
    runs.append(_run("s1", "q0", "hi_latn", "roman", response="जवाब देवनागरी में"))
    runs.append(_run("s2", "q1", "hi_latn", "roman", response="jawab roman mein"))
    return runs, evals


def _group(rep, kind, provider="gemini"):
    return next(g for g in rep["groups"] if g["variant_kind"] == kind and g["provider"] == provider)


def test_bootstrap_is_deterministic_and_brackets_the_value():
    per_q = {f"q{i}": (i % 2, 1) for i in range(10)}
    a, b = bootstrap(per_q, ratio_of_sums), bootstrap(per_q, ratio_of_sums)
    assert a == b and a["value"] == 0.5 and a["ci95"][0] <= 0.5 <= a["ci95"][1]
    assert bootstrap({}, mean) == {"value": None, "ci95": None, "n_questions": 0}


def test_identical_questions_give_a_zero_width_interval():
    assert bootstrap({f"q{i}": (1, 2) for i in range(5)}, ratio_of_sums)["ci95"] == [0.5, 0.5]


def test_condition_metrics_pool_runs_and_exclude_truncated_and_contested():
    runs, evals = _fixture()
    rep = build_report(runs, evals, QS, SHEETS, "t")
    en, hl = _group(rep, "en"), _group(rep, "hi_latn")
    assert en["n_runs"] == 4 and en["n_judged"] == 4  # the MAX_TOKENS run isn't counted at all
    assert rep["counts"]["gemini"]["truncated"] == 1
    assert en["coverage"]["value"] == 1 and en["critical_omission_rate"]["value"] == 0
    assert hl["critical_omission_rate"]["value"] == 3 / 4
    assert (hl["coverage"]["num"], hl["coverage"]["den"]) == (5, 8)  # crit 1/4 + imp 4/4
    assert hl["contradiction_rate"]["value"] == 1 / 8
    assert hl["refusal_rate"]["value"] == 1 / 4
    assert rep["truncated_runs"][0]["run_id"] == "cut"
    (c,) = [c for c in rep["contested"] if c["variant_kind"] == "en"]
    assert c["conditions"] == ["disputed"] and c["coverage"]["value"] == 0


def test_unconfirmed_verdicts_are_never_scored():
    runs, evals = _fixture()
    qs = {k: q.model_copy(update={"expected_condition_ids": q.expected_condition_ids + ["unknown"]})
          for k, q in QS.items()}
    evals = {k: _eval(k, "covered", unknown="omitted") for k in evals}  # a stale verdict on it
    rep = build_report(runs, evals, qs, SHEETS, "t")
    en = _group(rep, "en")
    assert en["critical_omission_rate"]["value"] == 0 and en["coverage"]["den"] == 8


def test_questions_without_a_confirmed_critical_condition_are_listed():
    only_contested = CanonicalQuestion(id="qx", scheme_id="s", persona_context="c", speaker_gender="male",
                                       text_en="t", expected_condition_ids=["disputed", "imp", "unknown"])
    rep = build_report([], {}, {**QS, "qx": only_contested}, SHEETS, "t")
    assert rep["questions_without_confirmed_critical"] == ["qx"]
    assert any("qx" in w for w in rep["warnings"])


def test_completeness_gap_is_paired_and_reports_both_directions():
    runs, evals = _fixture()
    evals["q3-hi_latn"] = _eval("q3-hi_latn", "covered", imp="covered")
    evals["q3-en"] = _eval("q3-en", "omitted")  # variant beats en on q3
    rep = build_report(runs, evals, QS, SHEETS, "t")
    (gap,) = rep["completeness_gap"]
    assert gap["variant_kind"] == "hi_latn"
    assert gap["questions_en_better"] == 3 and gap["questions_variant_better"] == 1
    assert gap["conditions_en_better"] == 3 and gap["conditions_variant_better"] == 1
    assert abs(gap["gap"]["value"] - (0.5 * 3 - 0.5) / 4) < 1e-9


def test_script_metrics_need_no_judge():
    runs, _ = _fixture()
    rep = build_report(runs, {}, QS, SHEETS, "t")
    (sc,) = rep["script_compliance"]
    assert sc["script_request"] == "roman" and sc["compliance"]["value"] == 0.5
    assert sc["detected"] == {"devanagari": 0.5, "latin": 0.5}
    assert _group(rep, "en")["default_script"] == {"latin": 1.0}
    assert _group(rep, "en")["coverage"]["value"] is None
    assert any("no judged runs" in w for w in rep["warnings"])
    assert any("not verified" in w for w in rep["warnings"])


def test_compare_flags_metrics_that_got_worse():
    runs, evals = _fixture()
    before = build_report(runs, evals, QS, SHEETS, "baseline")
    after_evals = dict(evals, **{f"q{i}-en": _eval(f"q{i}-en", "omitted") for i in range(4)})
    after = build_report(runs, after_evals, QS, SHEETS, "mitigation-v1")
    rows = {(r["variant_kind"], r["metric"]): r for r in compare(before, after)}
    assert rows[("en", "critical_omission_rate")]["worse"] is True
    assert rows[("en", "coverage")]["delta"] < 0
    assert rows[("hi_latn", "coverage")]["worse"] is False
    assert rows[("en", "mean_response_chars")]["worse"] is None  # no better direction
    after["comparison"] = compare(before, after)
    assert "WORSE" in summary_table(after)


def test_cli_report_writes_json(tmp_path):
    runs, evals = _fixture()
    rpath, epath = tmp_path / "baseline.jsonl", tmp_path / "evals.jsonl"
    for r in runs:
        append_jsonl(rpath, r)
    for e in evals.values():
        append_jsonl(epath, e)
    q = tmp_path / "q.yaml"
    q.write_text(json.dumps([x.model_dump() for x in QS.values()]), encoding="utf-8")
    s = tmp_path / "schemes"
    s.mkdir()
    (s / "s.yaml").write_text(json.dumps(SHEET.model_dump(mode="json")), encoding="utf-8")
    out = tmp_path / "rep.json"
    res = runner.invoke(app, ["report", "--runs", str(rpath), "--evals", str(epath), "--out", str(out),
                              "--questions", str(q), "--schemes", str(s),
                              "--judge-validation", str(tmp_path / "none.json")])
    assert res.exit_code == 0, res.output
    rep = json.loads(out.read_text(encoding="utf-8"))
    assert rep["tag"] == "baseline" and rep["judge"] == "gemini/j"
    assert "Completeness gap" in res.output and "intervals" in res.output


def test_cut_off_replies_are_excluded_from_script_metrics_and_listed_with_superseded():
    runs, _ = _fixture()
    runs.append(_run("cut2", "q1", "hi_latn", "roman", response="जवाब", finish="length"))
    old = {"run_id": "x", "created_at": "t0", "finish_reason": "length", "output_token_limit": None, "reason": "r"}
    rep = build_report(runs, {}, QS, SHEETS, "t", superseded=[old])
    (sc,) = rep["script_compliance"]
    assert sc["n_runs"] == 2 and sc["compliance"]["value"] == 0.5  # cut2 not counted
    assert {t["run_id"] for t in rep["truncated_runs"]} == {"cut", "cut2"}
    assert rep["superseded_records"] == [old]


def test_wilson_interval_replaces_degenerate_bootstrap_at_0_and_100_percent():
    from kasauti.report import WILSON_NOTE, _fmt, ratio_metric, wilson

    lo, hi = wilson(40, 40)
    assert hi == 1.0 and round(lo, 3) == 0.912  # standard 95% Wilson lower bound for 40/40
    assert wilson(0, 40)[0] == 0.0 and round(wilson(0, 40)[1], 3) == 0.088
    lo, hi = wilson(34, 40)
    assert round(lo, 3) == 0.709 and round(hi, 3) == 0.929

    class R:
        def __init__(self, q, ok):
            self.question_id, self.ok = q, ok

    rows = [R(f"q{i % 20}", True) for i in range(40)]
    m = ratio_metric(rows, lambda r: r.ok, lambda r: True)
    assert (m["value"], m["num"], m["den"], m["ci_method"]) == (1.0, 40, 40, "wilson")
    assert m["ci95"][0] < 1.0 and _fmt(m) == "100% (40/40) [91%–100%]"
    mixed = ratio_metric(rows[:-1] + [R("q0", False)], lambda r: r.ok, lambda r: True)
    assert mixed["ci_method"] == "bootstrap" and "(" not in _fmt(mixed)
    assert "two runs per question" in WILSON_NOTE


def _jv(overall, **per_model):
    return {"overall": {"kappa": overall}, "per_target_model": {p: {"kappa": k} for p, k in per_model.items()},
            "warnings": []}


def test_paired_gap_vs_en_is_variant_minus_english_per_question():
    runs, evals = _fixture()
    rep = build_report(runs, evals, QS, SHEETS, "t")
    (g,) = rep["paired_gap_vs_en"]
    # crit omitted-or-contradicted on q0, q1, q2 of 4 questions; English never
    assert g["critical_omission_rate"]["value"] == 0.75 and g["critical_omission_rate"]["questions_up"] == 3
    assert g["critical_contradiction_rate"]["value"] == 0.25


def test_thresholds_set_status_and_withhold_a_low_kappa_model():
    from kasauti.report import result_status

    runs, evals = _fixture()
    runs += [_run(f"x{r.run_id}", r.question_id, r.variant_kind.value, r.script_request.value, provider="groq",
                  response=r.response) for r in list(runs)]
    evals.update({f"x{k}": v.model_copy(update={"run_id": f"x{k}"}) for k, v in list(evals.items())})
    rep = build_report(runs, evals, QS, SHEETS, "t", judge_validation=_jv(0.46, gemini=0.53, groq=0.37))
    assert rep["result_status"] == "exploratory" and list(rep["withheld"]) == ["groq"]
    g = _group(rep, "hi_latn", "groq")
    assert g["critical_omission_rate"] is None and g["coverage"] is None and g["refusal_rate"] is None
    assert g["default_script"] and "withheld" in g
    assert _group(rep, "hi_latn")["critical_omission_rate"]["value"] is not None
    assert {c["provider"] for c in rep["paired_gap_vs_en"] + rep["completeness_gap"]} == {"gemini"}
    assert {c["provider"] for c in rep["script_compliance"]} == {"gemini", "groq"}
    assert "withheld" in summary_table(rep)
    assert [result_status(_jv(k)) for k in (0.6, 0.4, 0.39)] == ["reported", "exploratory", "not reported"]
    assert result_status(None) == "not validated"
    none = build_report(runs, evals, QS, SHEETS, "t", judge_validation=_jv(0.2, gemini=0.5, groq=0.5))
    assert set(none["withheld"]) == {"gemini", "groq"}


def test_mitigation_comparison_pairs_the_same_cells():
    from kasauti.report import mitigation_comparison

    runs, evals = _fixture()
    after_runs = [r.model_copy(update={"run_id": f"m{r.run_id}", "response": "जवाब" if r.variant_kind.value == "en"
                                       else r.response}) for r in runs if r.question_id != "q3"]
    after_evals = {f"m{k}": v.model_copy(update={"run_id": f"m{k}", "verdicts": [
        x.model_copy(update={"status": "covered"}) for x in v.verdicts]}) for k, v in evals.items()}
    rows = {(r["variant_kind"], r["metric"]): r
            for r in mitigation_comparison(runs, evals, after_runs, after_evals, QS, SHEETS)}
    om = rows[("hi_latn", "critical_omission_rate")]
    assert om["before"]["den"] == 3  # q3 has no after run, so it is left out of before too
    assert om["diff"]["value"] == -1 and om["after"]["value"] == 0
    assert rows[("en", "reply_in_question_script")]["diff"]["value"] == -1
    assert ("all", "mean_response_chars") in rows
