"""Deterministic fake model for tests and dry runs. Never touches the network."""

from __future__ import annotations

from typing import Optional


class MockProvider:
    name = "mock"

    def __init__(self, model: str = "mock-echo-1", replies: Optional[dict[str, str]] = None):
        self.model = model
        self.params: dict = {}
        self.replies = replies or {}

    def generate(self, prompt: str, system: Optional[str] = None) -> str:
        if prompt in self.replies:
            return self.replies[prompt]
        # Echo keeps the prompt's script, so script detection sees a realistic input.
        prefix = f"[system: {system}] " if system else ""
        return f"{prefix}{prompt}"
