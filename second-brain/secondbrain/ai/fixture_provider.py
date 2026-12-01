"""Offline provider that replays fixed responses. Used by tests; never calls the network."""
from __future__ import annotations

from typing import Callable

from .base import AIError


class FixtureProvider:
    name = "fixture"

    def __init__(self, responses: dict[str, dict] | Callable[[str, str], dict]):
        """`responses` maps task -> response, or is a function (task, user_payload) -> response."""
        self.responses = responses
        self.calls: list[dict] = []

    def generate_json(self, *, task: str, system: str, user: str, schema: dict) -> dict:
        self.calls.append({"task": task, "system": system, "user": user, "schema": schema})
        r = self.responses(task, user) if callable(self.responses) else self.responses.get(task)
        if r is None:
            raise AIError(f"no fixture for task {task!r}")
        return r

    def run_tools(self, *, task: str, system: str, messages: list[dict], tools: list[dict],
                  execute, max_steps: int = 15) -> str:
        """Replays a script: a list of steps, each {"tool_calls": [{"name", "input"}]} or {"text": "..."}.
        Tool results (or errors) are recorded in self.tool_results for assertions."""
        self.calls.append({"task": task, "system": system, "messages": messages, "tools": tools})
        script = self.responses(task, messages) if callable(self.responses) else self.responses.get(task)
        if script is None:
            raise AIError(f"no fixture for task {task!r}")
        self.tool_results = getattr(self, "tool_results", [])
        for step in script[:max_steps]:
            if "text" in step:
                return step["text"]
            for call in step.get("tool_calls", []):
                try:
                    self.tool_results.append({"name": call["name"], "ok": True, "result": execute(call["name"], call.get("input", {}))})
                except ValueError as e:
                    self.tool_results.append({"name": call["name"], "ok": False, "result": str(e)})
        raise AIError("script ended without a reply")
