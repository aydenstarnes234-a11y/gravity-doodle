"""A typed view over stored facts, with defaults for anything not yet known."""
from __future__ import annotations

from dataclasses import dataclass, field

DEFAULT_WAKE = "07:00"
DEFAULT_BED = "23:00"
DEFAULT_SESSION = 60
DEFAULT_TRAVEL = 15
DEFAULT_WORKOUTS_PER_WEEK = 4
DEFAULT_COOK_MINUTES = 30


@dataclass
class Profile:
    schedule: list[dict] = field(default_factory=list)      # [{id, data}]
    sleep: dict | None = None
    gym: dict | None = None
    income: list[dict] = field(default_factory=list)        # [data]
    expenses: list[dict] = field(default_factory=list)
    savings_goal: dict | None = None
    likes: list[str] = field(default_factory=list)
    dislikes: list[str] = field(default_factory=list)       # includes allergies
    allergies: list[str] = field(default_factory=list)
    cooking: dict | None = None
    goals: list[dict] = field(default_factory=list)
    logs: list[dict] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    no_school: list[dict] = field(default_factory=list)     # [data] date ranges with no school

    @classmethod
    def from_facts(cls, facts: list[dict]) -> "Profile":
        p = cls()
        for f in facts:
            c, d = f["category"], f["data"]
            if c == "schedule":
                p.schedule.append({"id": f["id"], "data": d})
            elif c == "sleep":
                p.sleep = d
            elif c == "gym":
                p.gym = d
            elif c == "income":
                p.income.append(d)
            elif c == "expense":
                p.expenses.append(d)
            elif c == "savings_goal":
                p.savings_goal = d
            elif c == "food":
                if d["sentiment"] == "like":
                    p.likes.append(d["item"])
                else:
                    p.dislikes.append(d["item"])
                    if d["sentiment"] == "allergy":
                        p.allergies.append(d["item"])
            elif c == "cooking":
                p.cooking = d
            elif c == "goal":
                p.goals.append(d)
            elif c == "log":
                p.logs.append(d)
            elif c == "note":
                p.notes.append(d["text"])
            elif c == "no_school":
                p.no_school.append(d)
        return p

    @property
    def wake(self) -> str:
        return (self.sleep or {}).get("wake") or DEFAULT_WAKE

    @property
    def bed(self) -> str:
        return (self.sleep or {}).get("bed") or DEFAULT_BED

    @property
    def session_minutes(self) -> int:
        return (self.gym or {}).get("session_minutes") or DEFAULT_SESSION

    @property
    def travel_minutes(self) -> int:
        t = (self.gym or {}).get("travel_minutes")
        return DEFAULT_TRAVEL if t is None else t

    @property
    def soccer_minutes(self) -> int:
        return (self.gym or {}).get("soccer_minutes") or 0

    @property
    def workouts_per_week(self) -> int:
        for g in self.goals:
            if g.get("workouts_per_week"):
                return g["workouts_per_week"]
        return DEFAULT_WORKOUTS_PER_WEEK

    @property
    def cook_minutes(self) -> int:
        m = (self.cooking or {}).get("max_minutes")
        return DEFAULT_COOK_MINUTES if m is None else m

    @property
    def food_budget_per_week(self) -> float | None:
        return (self.cooking or {}).get("food_budget_per_week")
