"""The one interface every model adapter implements.

Runner, replay and judge only ever talk to a Provider, so swapping Gemini
for gpt-oss on Groq (or for the mock in tests) changes nothing else.
"""

from __future__ import annotations

from typing import Optional, Protocol, runtime_checkable


@runtime_checkable
class Provider(Protocol):
    name: str    # e.g. "gemini", "groq", "mock"
    model: str   # exact model id sent to the API
    params: dict  # generation params sent with every call (stored in RunRecord)

    def generate(self, prompt: str, system: Optional[str] = None) -> str:
        """Return the model's reply text verbatim. Raise on API failure."""
        ...
