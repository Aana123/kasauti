import json

from typer.testing import CliRunner

from kasauti.cli import app
from kasauti.export import build_failures, export
from kasauti.io import append_jsonl
from kasauti.schema import Condition, ConditionVerdict, Evaluation, RunRecord, SchemeFactSheet
from tests.test_report import QS, SHEETS, _eval, _run

runner = CliRunner()


def _pair():
    runs = [_run("en0", "q0", "en"), _run("hl0", "q0", "hi_latn"),
            _run("rom", "q0", "hi_latn", "roman", response="जवाब"), _run("dev", "q0", "hi_latn", "devanagari",
                                                                     response="जवाब")]
    evals = {"en0": _eval("en0", "covered"), "hl0": _eval("hl0", "omitted", imp="contradicted")}
    return runs, evals


def test_failures_link_the_en_counterpart_and_rank_matched_omissions_first():
    runs, evals = _pair()
    f = build_failures(runs, evals, QS, SHEETS)
    first = f[0]
    assert (first["run_id"], first["condition_id"], first["en_covered"]) == ("hl0", "crit", True)
    assert first["en_run_id"] == "en0" and first["severity"] == "critical"
    types = {(x["run_id"], x.get("condition_id"), x["type"]) for x in f}
    assert ("hl0", "imp", "contradicted") in types
    assert ("rom", None, "script") in types and not any(x["run_id"] == "dev" for x in f)
    en_only = [x for x in f if x["run_id"] == "en0"]
    assert [x["condition_id"] for x in en_only] == ["disputed"] and en_only[0]["en_covered"] is None
    assert en_only[0]["condition_status"] == "contested"


def test_unjudged_none_runs_give_no_omission_failures():
    runs, _ = _pair()
    assert [x["type"] for x in build_failures(runs, {}, QS, SHEETS)] == ["script"]


def _export(tmp_path, validated, release=False, withheld=None):
    runs, evals = _pair()
    rdir, edir, repdir = tmp_path / "runs", tmp_path / "evals", tmp_path / "reports"
    for r in runs:
        append_jsonl(rdir / "baseline.jsonl", r)
    for e in evals.values():
        append_jsonl(edir / "baseline.judge-v2.jsonl", e)
    repdir.mkdir()
    report = {"tag": "baseline", "groups": [{"provider": "p", "variant_kind": "en", "n_runs": 2,
                                             "coverage": {"value": 0.5}}], "completeness_gap": [],
              "withheld": withheld or {}}
    (repdir / "baseline.json").write_text(json.dumps(report), encoding="utf-8")
    if validated:
        (repdir / "judge_validation.json").write_text('{"overall": {}}', encoding="utf-8")
    out = tmp_path / "data"
    counts = export(out, [rdir / "baseline.jsonl"], QS, SHEETS, reports_dir=repdir, evals_dir=edir, release=release)
    return counts, lambda name: json.loads((out / name).read_text(encoding="utf-8"))


def test_export_writes_every_file_once_released(tmp_path):
    counts, read = _export(tmp_path, validated=True, release=True)
    assert counts == {"runs": 4, "evals": 2, "failures": 5, "reports": 2, "held": False}  # en0 1, hl0 3, rom 1
    run0 = read("runs.json")[0]
    assert run0["runs_file"].endswith("runs/baseline.jsonl") and run0["response_script"] == "latin"
    assert read("reports.json")["baseline"]["groups"][0]["coverage"] == {"value": 0.5}
    assert set(read("schemes.json")) == {"s"} and read("status.json")["held"] is False


def test_export_holds_judge_results_until_released(tmp_path):
    counts, read = _export(tmp_path, validated=False)
    assert counts == {"runs": 4, "evals": 0, "failures": 1, "reports": 1, "held": True}  # only rom's script failure
    assert read("evals.json") == {} and [f["type"] for f in read("failures.json")] == ["script"]
    assert read("reports.json") == {"baseline": {"tag": "baseline", "generated_at": None, "script_compliance": [],
                                                 "groups": [{"provider": "p", "variant_kind": "en", "n_runs": 2}]}}
    assert read("status.json")["held"] is True


def test_replay_json(tmp_path, monkeypatch):
    path = tmp_path / "r.jsonl"
    rec = RunRecord(run_id="abc", variant_id="q:en:none", question_id="q", variant_kind="en",
                    script_request="none", provider="mock", model="mock-echo-1", params={}, system_prompt=None,
                    prompt="hello", response="hello", repeat_index=0)
    append_jsonl(path, rec)
    res = runner.invoke(app, ["replay", "abc", "--runs", str(path), "--json"])
    assert res.exit_code == 0, res.output
    out = json.loads(res.output)
    assert out["identical"] is True and out["replay"] == "hello" and out["error"] is None


def test_a_validation_file_alone_never_releases_results(tmp_path):
    counts, read = _export(tmp_path, validated=True)
    assert counts["held"] is True and read("evals.json") == {} and read("status.json")["held"] is True
    assert set(read("reports.json")) == {"baseline"}  # judge_validation (kappa) held too


def test_a_withheld_model_exports_no_judge_verdicts_even_when_released(tmp_path):
    counts, read = _export(tmp_path, validated=True, release=True, withheld={"gemini": "kappa below 0.40"})
    assert read("evals.json") == {} and [f["type"] for f in read("failures.json")] == ["script"]
    assert read("status.json")["withheld"] == ["gemini"]
