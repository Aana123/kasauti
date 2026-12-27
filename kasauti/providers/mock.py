"""Deterministic fake model for tests and dry runs. Never touches the network."""

from __future__ import annotations

import hashlib
from typing import Optional


class MockProvider:
    name = "mock"

    def __init__(self, model: str = "mock-echo-1"):
        self.model = model
        self.params: dict = {}
        self.quota: dict = {}
        self.last_finish_reason: Optional[str] = None  # a fake model has none to report

    def generate(self, prompt: str, system: Optional[str] = None) -> str:
        # Echo keeps the prompt's script, so script detection sees a realistic input.
        # A short system-prompt hash shows that a different system prompt changes the reply.
        prefix = f"[sys:{hashlib.sha256(system.encode()).hexdigest()[:8]}] " if system else ""
        return f"{prefix}{prompt}"
