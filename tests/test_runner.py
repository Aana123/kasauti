import json

import httpx
import pytest
from typer.testing import CliRunner

from kasauti.cli import app
from kasauti.io import append_jsonl, read_jsonl
from kasauti.providers import MockProvider, http
from kasauti.providers.http import RateLimitError, post_json
from kasauti.runner import REPEATS, done_run_ids, format_quota, load_variants, run_matrix
from kasauti.schema import RunRecord, ScriptRequest
from tests.test_io_providers_cli import VARIANTS

GROQ_429 = {"retry-after": "864", "x-should-retry": "false",
            "x-ratelimit-limit-requests": "100", "x-ratelimit-remaining-requests": "0",
            "x-ratelimit-reset-requests": "24h0m0s"}


def _fake_http(monkeypatch, responses):
    """Serve httpx.Responses in order; record sleeps instead of sleeping."""
    sleeps, queue = [], list(responses)
    monkeypatch.setattr(http.httpx, "post", lambda *a, **k: queue.pop(0))
    monkeypatch.setattr(http.time, "sleep", sleeps.append)
    return sleeps


def _resp(status, headers=None, body=None):
    return httpx.Response(status, headers=headers or {}, json=body or {"error": {"message": "nope"}})


# --- post_json fail-fast ---------------------------------------------------

def test_long_retry_after_raises_rate_limit_error_without_sleeping(monkeypatch):
    sleeps = _fake_http(monkeypatch, [_resp(429, GROQ_429)])
    quota = {}
    with pytest.raises(RateLimitError) as e:
        post_json("u", {}, {}, quota=quota)
    assert e.value.retry_after == 864 and sleeps == []
    assert quota["x-ratelimit-remaining-requests"] == "0"  # headers kept even on a 429


@pytest.mark.parametrize("headers", [{"x-should-retry": "false", "retry-after": "2"}, {"retry-after": "61"}])
def test_either_signal_alone_fails_fast(monkeypatch, headers):
    _fake_http(monkeypatch, [_resp(429, headers)])
    with pytest.raises(RateLimitError):
        post_json("u", {}, {})


def test_gemini_daily_quota_fails_fast(monkeypatch):
    body = {"error": {"message": "quota", "details": [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure",
         "violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]},
        {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "20s"}]}}
    _fake_http(monkeypatch, [_resp(429, body=body)])
    with pytest.raises(RateLimitError):
        post_json("u", {}, {})


def test_short_retry_after_still_waits_and_retries(monkeypatch):
    ok = httpx.Response(200, headers={"x-ratelimit-remaining-tokens": "7000"}, json={"a": 1})
    sleeps = _fake_http(monkeypatch, [_resp(429, {"retry-after": "3"}), ok])
    quota = {}
    assert post_json("u", {}, {}, quota=quota) == {"a": 1}
    assert sleeps == [3.0] and quota["x-ratelimit-remaining-tokens"] == "7000"


# --- runner ----------------------------------------------------------------

class QuotaMock(MockProvider):
    """Succeeds `budget` times, then hits a daily quota."""

    def __init__(self, budget):
        super().__init__()
        self.budget, self.calls = budget, 0

    def generate(self, prompt, system=None):
        self.calls += 1
        if self.calls > self.budget:
            self.quota = {"x-ratelimit-limit-requests": "100", "x-ratelimit-remaining-requests": "0",
                          "x-ratelimit-reset-requests": "24h0m0s"}
            raise RateLimitError("HTTP 429: RPD exhausted", retry_after=864)
        return super().generate(prompt, system)


def test_runner_stops_on_rate_limit_and_resumes_next_day(tmp_path):
    out = tmp_path / "runs.jsonl"
    day1 = QuotaMock(budget=2)
    s = run_matrix(VARIANTS, day1, out, repeats=2)
    assert (s.planned, s.ok, s.errors, s.remaining) == (6, 2, 1, 4)
    assert day1.calls == 3  # no calls after the rate limit
    assert "RateLimitError" in s.stopped and s.quota["x-ratelimit-remaining-requests"] == "0"
    errored = [r for r in read_jsonl(out, RunRecord) if r.error]
    assert len(errored) == 1 and errored[0].error.startswith("RateLimitError")  # recorded

    s = run_matrix(VARIANTS, QuotaMock(budget=100), out, repeats=2)  # quota reset
    assert (s.skipped, s.ok, s.remaining, s.stopped) == (2, 4, 0, None)
    assert len(done_run_ids(out)) == 6
    s = run_matrix(VARIANTS, QuotaMock(budget=100), out, repeats=2)
    assert (s.skipped, s.ok) == (6, 0)  # nothing re-sent


def test_runner_filters_script_requests(tmp_path):
    s = run_matrix(VARIANTS, MockProvider(), tmp_path / "r.jsonl", repeats=1,
                   script_requests={ScriptRequest.none})
    assert s.planned == 2  # en/none and hi_deva/none; hi_latn/roman skipped


def test_load_variants_from_directory_ignores_review_sheet(tmp_path):
    for v in VARIANTS:
        append_jsonl(tmp_path / f"{v.question_id}.jsonl", v)
    (tmp_path / "REVIEW.md").write_text("# not jsonl", encoding="utf-8")
    assert load_variants(tmp_path) == VARIANTS


def test_format_quota():
    assert format_quota({}).startswith("not exposed")
    assert format_quota({"x-ratelimit-limit-requests": "100", "x-ratelimit-remaining-requests": "37",
                         "x-ratelimit-reset-requests": "9h"}) == "requests 37/100 left (resets 9h)"


def test_cli_run_exit_code_and_quota_line(tmp_path, monkeypatch):
    import kasauti.cli as cli

    v = tmp_path / "v.jsonl"
    for x in VARIANTS:
        append_jsonl(v, x)
    out = tmp_path / "r.jsonl"
    monkeypatch.setattr(cli, "get_provider", lambda name, model=None: QuotaMock(budget=1))
    res = CliRunner().invoke(app, ["run", "--variants", str(v), "--out", str(out)])
    assert res.exit_code == 2
    assert "requests 0/100 left (resets 24h0m0s)" in res.output
    assert f"{len(VARIANTS) * REPEATS - 1} runs left" in res.output

    monkeypatch.setattr(cli, "get_provider", lambda name, model=None: QuotaMock(budget=100))
    res = CliRunner().invoke(app, ["run", "--variants", str(v), "--out", str(out)])
    assert res.exit_code == 0 and "all runs complete" in res.output
