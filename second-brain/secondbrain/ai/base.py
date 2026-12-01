"""The single AI interface. Swap providers by implementing `generate_json`."""
from __future__ import annotations

import os
from typing import Callable, Protocol


class AIError(RuntimeError):
    """The provider failed or returned something unusable."""


class AIUnavailable(AIError):
    """No provider configured (e.g. missing API key)."""


class AIProvider(Protocol):
    name: str

    def run_tools(self, *, task: str, system: str, messages: list[dict], tools: list[dict],
                  execute: Callable[[str, dict], str], max_steps: int = 15) -> str:
        """Chat with tools: let the model call `execute(name, input)` until it answers.

        `execute` returns the tool's text result or raises ValueError (sent back as an error
        result). Returns the model's final text.
        """
        ...

    def generate_json(self, *, task: str, system: str, user: str, schema: dict) -> dict:
        """Return a dict matching `schema`.

        `task` names the call ("extract", "brief") for logging and test fixtures.
        `user` is the ENTIRE payload sent about you - nothing else is attached.
        """
        ...


class NoProvider:
    name = "none"

    def __init__(self, reason: str):
        self.reason = reason

    def generate_json(self, **_):
        raise AIUnavailable(self.reason)

    def run_tools(self, **_):
        raise AIUnavailable(self.reason)


def get_provider() -> AIProvider:
    """Pick the provider from SECOND_BRAIN_PROVIDER (default: anthropic)."""
    which = os.environ.get("SECOND_BRAIN_PROVIDER", "anthropic").lower()
    if which == "anthropic":
        from .anthropic_provider import AnthropicProvider, has_credentials
        if not has_credentials():
            return NoProvider("ANTHROPIC_API_KEY is not set. See README > Setup.")
        return AnthropicProvider()
    if which == "none":
        return NoProvider("AI disabled (SECOND_BRAIN_PROVIDER=none).")
    raise ValueError(f"Unknown SECOND_BRAIN_PROVIDER={which!r}")
