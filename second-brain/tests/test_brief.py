from datetime import date

from secondbrain.ai.fixture_provider import FixtureProvider
from secondbrain.ai.base import NoProvider
from secondbrain.brief import build_brief, check_meals
from secondbrain.db import DB
from tests.example_profile import seed

TUE = date(2026, 12, 1)

AI_BRIEF = {
    "headline": "Busy Tuesday: train after school, eat before your shift.",
    "priorities": ["Gym at 3pm", "Pack dinner for work", "Move $69 to savings"],
    "money_move": "Move $69 to savings now.",
    "meals": [
        {"slot": "breakfast", "name": "Spicy scrambled eggs", "minutes": 8, "est_cost": 1.5,
         "ingredients": ["eggs", "hot sauce"], "steps": ["Whisk", "Scramble"], "why": "Protein"},
        {"slot": "lunch", "name": "Mushroom rice bowl", "minutes": 10, "est_cost": 3,
         "ingredients": ["rice", "mushroom"], "steps": ["Cook"], "why": "x"},
        {"slot": "dinner", "name": "Chicken and rice", "minutes": 35, "est_cost": 4,
         "ingredients": ["chicken", "rice"], "steps": ["Cook rice", "Sear chicken"], "why": "Protein"},
    ],
}


def seeded():
    db = DB(":memory:")
    seed(db, TUE)
    return db


def test_brief_with_ai_filters_disliked_and_flags_slow_meals():
    db = seeded()
    p = FixtureProvider({"brief": AI_BRIEF})
    b = build_brief(db, p, TUE)
    names = [m["name"] for m in b["ai"]["meals"]]
    assert "Mushroom rice bowl" not in names
    assert any("mushroom" in w for w in b["meal_warnings"])
    dinner = [m for m in b["ai"]["meals"] if m["slot"] == "dinner"][0]
    assert "over your 20-min limit" in dinner["why"]
    assert b["priorities"] == AI_BRIEF["priorities"]
    # meals attached to timeline slots
    assert any(i.get("meal", {}).get("name") == "Spicy scrambled eggs" for i in b["plan"]["items"])


def test_brief_payload_is_minimal():
    db = seeded()
    p = FixtureProvider({"brief": AI_BRIEF})
    build_brief(db, p, TUE)
    sent = p.calls[0]["user"]
    assert "Corner Market" not in sent          # job location / income source not sent
    assert "Downtown Fitness" not in sent       # gym name not sent
    assert "mushrooms" in sent and "chicken" in sent
    assert '"weekly_allowance"' in sent


def test_brief_is_cached_until_profile_changes():
    db = seeded()
    p = FixtureProvider({"brief": AI_BRIEF})
    build_brief(db, p, TUE)
    build_brief(db, p, TUE)
    assert len(p.calls) == 1
    db.add_fact("food", {"item": "tuna", "sentiment": "like"})
    build_brief(db, p, TUE)
    assert len(p.calls) == 2
    build_brief(db, p, TUE, force=True)
    assert len(p.calls) == 3


def test_brief_without_ai_still_has_plan_and_money():
    db = seeded()
    b = build_brief(db, NoProvider("no key"), TUE)
    assert b["ai"] is None and b["ai_error"] == "no key"
    kinds = {i["kind"] for i in b["plan"]["items"]}
    assert {"school", "work", "meal", "wind_down"} <= kinds
    assert len(b["priorities"]) == 3
    assert b["money_move"]
    assert b["money"]["week_spent"] == 18.5  # seed's takeout yesterday (Monday, same week)
    assert "skipped Monday" in b["progress"]["workouts"]
