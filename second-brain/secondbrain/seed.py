"""Example profile so the app runs immediately. Replace it by talking to the app or via Profile > Wipe."""
from __future__ import annotations

from datetime import date, timedelta

from .db import DB

SEED_FACTS = [
    ("schedule", {"label": "School", "kind": "school", "days": ["mon", "tue", "wed", "thu", "fri"], "start": "08:00", "end": "14:45", "location": None}),
    ("schedule", {"label": "Work", "kind": "work", "days": ["tue", "thu"], "start": "17:00", "end": "22:00", "location": "Corner Market"}),
    ("schedule", {"label": "Free time", "kind": "free", "days": ["sat", "sun"], "start": "12:00", "end": None, "location": None}),
    ("sleep", {"wake": "07:00", "bed": "23:00"}),
    ("gym", {"name": "Downtown Fitness", "location": None, "session_minutes": 60, "travel_minutes": 15}),
    ("income", {"amount": 250.0, "period": "week", "source": "Corner Market job"}),
    ("expense", {"name": "Phone", "amount": 45.0, "period": "month", "category": "bills"}),
    ("expense", {"name": "Car insurance", "amount": 120.0, "period": "month", "category": "transport"}),
    ("expense", {"name": "Gym membership", "amount": 25.0, "period": "month", "category": "health"}),
    ("savings_goal", {"amount": 300.0, "period": "month"}),
    ("food", {"item": "chicken", "sentiment": "like"}),
    ("food", {"item": "rice", "sentiment": "like"}),
    ("food", {"item": "eggs", "sentiment": "like"}),
    ("food", {"item": "spicy food", "sentiment": "like"}),
    ("food", {"item": "mushrooms", "sentiment": "dislike"}),
    ("cooking", {"max_minutes": 20, "food_budget_per_week": 60.0}),
    ("goal", {"area": "health", "text": "Build muscle and get lean", "target": "Lift 4x/week for 12 weeks", "workouts_per_week": 4}),
    ("goal", {"area": "money", "text": "Build an emergency fund", "target": "$1,000 saved in 90 days", "workouts_per_week": None}),
]


def seed(db: DB, today: date | None = None) -> None:
    today = today or date.today()
    for category, data in SEED_FACTS:
        db.add_fact(category, data, origin="seed")
    y = (today - timedelta(days=1)).isoformat()
    db.add_fact("log", {"type": "workout_skipped", "date": y, "description": "Skipped the gym", "amount": None, "category": None}, origin="seed")
    db.add_fact("log", {"type": "spend", "date": y, "description": "Ordered food", "amount": 18.5, "category": "takeout"}, origin="seed")
