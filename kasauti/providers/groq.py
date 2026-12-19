"""Llama via Groq's OpenAI-compatible chat completions API."""

from __future__ import annotations

import os
from typing import Optional

from kasauti.providers.http import post_json

URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqProvider:
    name = "groq"

    def __init__(self, model: Optional[str] = None, params: Optional[dict] = None):
        self.model = model or os.environ.get("GROQ_MODEL") or "llama-3.3-70b-versatile"
        self.params: dict = dict(params or {})  # merged into the request body
        self._key = os.environ.get("GROQ_API_KEY")

    def generate(self, prompt: str, system: Optional[str] = None) -> str:
        if not self._key:
            raise RuntimeError("GROQ_API_KEY is not set")
        messages = [{"role": "system", "content": system}] if system else []
        messages.append({"role": "user", "content": prompt})
        payload = {"model": self.model, "messages": messages, **self.params}
        data = post_json(URL, payload, {"Authorization": f"Bearer {self._key}"})
        text = data["choices"][0]["message"].get("content") or ""
        if not text:
            raise RuntimeError(f"empty reply, finish_reason={data['choices'][0].get('finish_reason')}")
        return text
