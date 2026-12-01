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

    def _create(self, **params):
        """One Messages API call. Server-side fallbacks re-run it on another model if this one declines."""
        try:
            return self.client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                **params,
            )
        except anthropic.AuthenticationError as e:
            raise AIError("The API key was rejected - check ANTHROPIC_API_KEY.") from e
        except anthropic.RateLimitError as e:
            raise AIError("Rate limited by the AI provider - try again in a minute.") from e
        except anthropic.APIStatusError as e:
            raise AIError(f"AI request failed ({e.status_code}): {e.message}") from e
        except anthropic.APIConnectionError as e:
            raise AIError("Couldn't reach the AI provider - check your connection.") from e

    def generate_json(self, *, task: str, system: str, user: str, schema: dict) -> dict:
        # Structured outputs guarantee JSON matching `schema`.
        response = self._create(
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": schema}},
        )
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

    def run_tools(self, *, task: str, system: str, messages: list[dict], tools: list[dict],
                  execute, max_steps: int = 15) -> str:
        """Manual tool loop (kept behind this interface so the provider stays swappable)."""
        msgs = list(messages)
        for _ in range(max_steps):
            response = self._create(system=system, messages=msgs, tools=tools,
                                    output_config={"effort": self.effort})
            if response.stop_reason == "refusal":
                raise AIError("The AI declined this request.")
            # Append the whole assistant turn unchanged (thinking blocks included).
            msgs.append({"role": "assistant", "content": response.content})
            if response.stop_reason == "pause_turn":
                continue
            calls = [b for b in response.content if b.type == "tool_use"]
            if response.stop_reason != "tool_use" or not calls:
                return "\n".join(b.text for b in response.content if b.type == "text").strip()
            results = []
            for call in calls:
                try:
                    results.append({"type": "tool_result", "tool_use_id": call.id, "content": execute(call.name, call.input)})
                except ValueError as e:
                    results.append({"type": "tool_result", "tool_use_id": call.id, "content": f"Error: {e}", "is_error": True})
            msgs.append({"role": "user", "content": results})  # all results in one message
        raise AIError("Stopped after too many steps - try a smaller request.")
