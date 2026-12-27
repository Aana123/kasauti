"""Shared HTTP helper for API adapters: POST JSON with retry on short rate limits.

Free-tier quotas run out for hours, not seconds. When the API says waiting
won't help soon, post_json raises RateLimitError at once instead of sleeping,
so the runner can record it, stop, and be resumed the next day.
"""

from __future__ import annotations

import re
import time
from typing import Optional

import httpx

RETRY_STATUS = {429, 500, 502, 503, 504}
MAX_WAIT_S = 60.0  # longer retry-after than this: give up now, resume later
QUOTA_HEADER_PREFIX = "x-ratelimit-"


class RateLimitError(RuntimeError):
    """Quota exhausted for longer than MAX_WAIT_S. Re-run later; the batch resumes."""

    def __init__(self, message: str, retry_after: Optional[float] = None):
        super().__init__(message)
        self.retry_after = retry_after


def _error_message(r: httpx.Response) -> str:
    """Both Gemini and Groq put the human-readable reason in error.message."""
    try:
        return str(r.json()["error"]["message"])
    except (ValueError, KeyError, TypeError):
        return r.text[:500]


def _retry_after(r: httpx.Response) -> Optional[float]:
    """Seconds to wait: Groq sends a retry-after header, Gemini a RetryInfo retryDelay ("38s")."""
    value = r.headers.get("retry-after")
    if value and value.replace(".", "", 1).isdigit():
        return float(value)
    try:
        for d in r.json()["error"].get("details", []):
            if m := re.fullmatch(r"([\d.]+)s", str(d.get("retryDelay", ""))):
                return float(m.group(1))
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


def _is_daily_quota(r: httpx.Response) -> bool:
    """Gemini names the exhausted quota in QuotaFailure details, e.g. '...PerDay...'."""
    try:
        details = r.json()["error"].get("details", [])
    except (ValueError, KeyError, TypeError, AttributeError):
        return False
    return any(
        "PerDay" in str(v.get("quotaId", ""))
        for d in details for v in d.get("violations", []) if isinstance(v, dict)
    )


def post_json(
    url: str,
    payload: dict,
    headers: dict,
    timeout: float = 120.0,
    max_attempts: int = 5,
    base_delay: float = 2.0,
    quota: Optional[dict] = None,
) -> dict:
    """quota: if given, updated in place with the x-ratelimit-* headers of every response."""
    last: Optional[Exception] = None
    for attempt in range(max_attempts):
        try:
            r = httpx.post(url, json=payload, headers=headers, timeout=timeout)
        except httpx.TransportError as e:
            last = e
        else:
            if quota is not None:
                quota.update({k.lower(): v for k, v in r.headers.items()
                              if k.lower().startswith(QUOTA_HEADER_PREFIX)})
            if r.status_code not in RETRY_STATUS:
                if r.status_code >= 400:
                    raise RuntimeError(f"HTTP {r.status_code}: {_error_message(r)}")
                return r.json()
            wait = _retry_after(r)
            if r.status_code == 429 and (
                r.headers.get("x-should-retry", "").lower() == "false"
                or (wait is not None and wait > MAX_WAIT_S)
                or _is_daily_quota(r)
            ):
                raise RateLimitError(f"HTTP 429: {_error_message(r)}", retry_after=wait)
            last = RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
            if wait is not None:
                time.sleep(wait)
                continue
        if attempt < max_attempts - 1:
            time.sleep(base_delay * 2 ** attempt)
    raise RuntimeError(f"gave up after {max_attempts} attempts: {last}")
