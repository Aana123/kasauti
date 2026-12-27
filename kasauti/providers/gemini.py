"""Google Gemini via the AI Studio REST API."""

from __future__ import annotations

import os
from typing import Optional

from kasauti.providers.http import post_json

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiProvider:
    name = "gemini"

    def __init__(self, model: Optional[str] = None, params: Optional[dict] = None):
        self.model = model or os.environ.get("GEMINI_MODEL") or "gemini-2.5-flash"
        self.params: dict = dict(params or {})  # sent as generationConfig
        self.last_finish_reason: Optional[str] = None  # finishReason of the latest call
        self.quota: dict = {}  # x-ratelimit-* headers from the latest response
        self._key = os.environ.get("GEMINI_API_KEY")

    def generate(self, prompt: str, system: Optional[str] = None) -> str:
        if not self._key:
            raise RuntimeError("GEMINI_API_KEY is not set")
        self.last_finish_reason = None
        payload: dict = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        if self.params:
            payload["generationConfig"] = self.params
        # Gemini sends no x-ratelimit-* headers, so quota stays empty.
        data = post_json(URL.format(model=self.model), payload, {"x-goog-api-key": self._key},
                         quota=self.quota)
        candidates = data.get("candidates") or []
        if not candidates:
            raise RuntimeError(f"no candidates: {data.get('promptFeedback')}")
        self.last_finish_reason = candidates[0].get("finishReason")
        parts = candidates[0].get("content", {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        if not text:
            raise RuntimeError(f"empty reply, finishReason={candidates[0].get('finishReason')}")
        return text
