"""Shared HTTP helper for API adapters: POST JSON with retry on rate limits."""

from __future__ import annotations

import time
from typing import Optional

import httpx

RETRY_STATUS = {429, 500, 502, 503, 504}


def _error_message(r: httpx.Response) -> str:
    """Both Gemini and Groq put the human-readable reason in error.message."""
    try:
        return str(r.json()["error"]["message"])
    except (ValueError, KeyError, TypeError):
        return r.text[:500]


def post_json(
    url: str,
    payload: dict,
    headers: dict,
    timeout: float = 120.0,
    max_attempts: int = 5,
    base_delay: float = 2.0,
) -> dict:
    last: Optional[Exception] = None
    for attempt in range(max_attempts):
        try:
            r = httpx.post(url, json=payload, headers=headers, timeout=timeout)
        except httpx.TransportError as e:
            last = e
        else:
            if r.status_code not in RETRY_STATUS:
                if r.status_code >= 400:
                    raise RuntimeError(f"HTTP {r.status_code}: {_error_message(r)}")
                return r.json()
            last = RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
            retry_after = r.headers.get("retry-after")
            if retry_after and retry_after.replace(".", "", 1).isdigit():
                time.sleep(float(retry_after))
                continue
        if attempt < max_attempts - 1:
            time.sleep(base_delay * 2 ** attempt)
    raise RuntimeError(f"gave up after {max_attempts} attempts: {last}")
