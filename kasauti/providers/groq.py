"""openai/gpt-oss-120b via Groq's OpenAI-compatible chat completions API.

gpt-oss is a reasoning model. Only the final answer (message.content) is ever
returned; the reasoning trace is not requested and, if present, is ignored.
"""

from __future__ import annotations

import os
from typing import Optional

from kasauti.providers.http import post_json

URL = "https://api.groq.com/openai/v1/chat/completions"

# Fixed for the whole study so every run thinks with the same budget.
# Both keys are sent with every call, so they land in RunRecord.params.
REASONING_PARAMS = {"reasoning_effort": "medium", "include_reasoning": False}

# Harmony-format channel markers; seeing one in content means reasoning leaked.
_LEAK_MARKERS = ("<|channel|>", "<|start|>", "<|message|>")


class GroqProvider:
    name = "groq"

    def __init__(self, model: Optional[str] = None, params: Optional[dict] = None):
        self.model = model or os.environ.get("GROQ_MODEL") or "openai/gpt-oss-120b"
        # merged into the request body; callers may add keys but not change the reasoning settings.
        # Study runs pass none, so sampling is the provider default (SPEC 3.4).
        self.params: dict = {**(params or {}), **REASONING_PARAMS}
        self.last_finish_reason: Optional[str] = None  # finish_reason of the latest call
        self.quota: dict = {}  # x-ratelimit-* headers from the latest response
        self._key = os.environ.get("GROQ_API_KEY")

    def generate(self, prompt: str, system: Optional[str] = None) -> str:
        if not self._key:
            raise RuntimeError("GROQ_API_KEY is not set")
        self.last_finish_reason = None
        messages = [{"role": "system", "content": system}] if system else []
        messages.append({"role": "user", "content": prompt})
        payload = {"model": self.model, "messages": messages, **self.params}
        data = post_json(URL, payload, {"Authorization": f"Bearer {self._key}"}, quota=self.quota)
        self.last_finish_reason = data["choices"][0].get("finish_reason")
        # Never fall back to message.reasoning: content is the answer the user would see.
        text = data["choices"][0]["message"].get("content") or ""
        if not text:
            raise RuntimeError(f"empty reply, finish_reason={data['choices'][0].get('finish_reason')}")
        if any(m in text for m in _LEAK_MARKERS):
            raise RuntimeError("reply contains reasoning-channel markers; refusing to store it")
        return text
