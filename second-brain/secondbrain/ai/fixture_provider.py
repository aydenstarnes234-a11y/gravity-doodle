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
