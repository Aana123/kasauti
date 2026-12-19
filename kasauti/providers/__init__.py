from __future__ import annotations

from typing import Optional

from kasauti.providers.base import Provider
from kasauti.providers.mock import MockProvider


def get_provider(name: str, model: Optional[str] = None) -> Provider:
    if name == "mock":
        return MockProvider(model) if model else MockProvider()
    # gemini / groq adapters arrive in M3.
    raise ValueError(f"unknown provider: {name!r}")


__all__ = ["Provider", "MockProvider", "get_provider"]
