"""Claude implementation of the AI interface (Anthropic Python SDK)."""
from __future__ import annotations

import json
import os

import anthropic

from .base import AIError

DEFAULT_MODEL = "claude-opus-5-5"


def has_credentials() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, model: str | None = None, effort: str | None = None):
        self.client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
        self.model = model or os.environ.get("SECOND_BRAIN_MODEL", DEFAULT_MODEL)
        self.effort = effort or os.environ.get("SECOND_BRAIN_EFFORT", "medium")

    def generate_json(self, *, task: str, system: str, user: str, schema: dict) -> dict:
        try:
            # Structured outputs guarantee JSON matching `schema`. Server-side fallbacks
            # re-run the request on another model if this one declines.
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                system=system,
                messages=[{"role": "user", "content": user}],
                output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": schema}},
            )
        except anthropic.AuthenticationError as e:
            raise AIError("The API key was rejected - check ANTHROPIC_API_KEY.") from e
        except anthropic.RateLimitError as e:
            raise AIError("Rate limited by the AI provider - try again in a minute.") from e
        except anthropic.APIStatusError as e:
            raise AIError(f"AI request failed ({e.status_code}): {e.message}") from e
        except anthropic.APIConnectionError as e:
            raise AIError("Couldn't reach the AI provider - check your connection.") from e

        if response.stop_reason == "refusal":
            raise AIError("The AI declined this request.")
        if response.stop_reason == "max_tokens":
            raise AIError("The AI response was cut off.")
        text = next((b.text for b in response.content if b.type == "text"), None)
        if not text:
            raise AIError("The AI returned no text.")
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise AIError("The AI returned invalid JSON.") from e
