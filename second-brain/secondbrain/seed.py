"""Seed profile: loaded when the database is empty (or via What I know > Reset to seed profile).

Values marked "default" were not given and can be corrected in the app.
"""
from __future__ import annotations

from datetime import date

from .db import DB

WORK = "Uncle June's / T-Rex Barbecue, Savannah"

# Bryan County Schools 2026-2027: days with no school
NO_SCHOOL = [
    ("Labor Day", "2026-09-07", "2026-09-07"),
    ("PL day", "2026-09-08", "2026-09-08"),
    ("Fall Break", "2026-10-09", "2026-10-12"),
    ("PL day", "2026-10-13", "2026-10-13"),
    ("Thanksgiving Break", "2026-11-23", "2026-11-27"),
    ("Winter Break", "2026-12-21", "2027-01-01"),
    ("In-service", "2027-01-04", "2027-01-04"),
    ("MLK Day", "2027-01-18", "2027-01-18"),
    ("Winter Break", "2027-02-12", "2027-02-15"),
    ("PL day", "2027-02-16", "2027-02-16"),
    ("PL day", "2027-03-17", "2027-03-17"),
    ("Spring Break", "2027-04-05", "2027-04-09"),
    ("In-service", "2027-05-24", "2027-05-25"),
    ("Memorial Day", "2027-05-31", "2027-05-31"),
]

SEED_FACTS = [
    # School: leave home at 7:00 (30 min drive), class 7:30-12:45, first to last day of the school year
    ("schedule", {"label": "School", "kind": "school", "days": ["mon", "tue", "wed", "thu", "fri"],
                  "start": "07:30", "end": "12:45", "location": "Richmond Hill High School",
                  "commute_minutes": 30, "start_date": "2026-08-05", "end_date": "2027-05-21"}),
    # Shifts: "close" = service ends; out by ~10:30-10:45, home ~11:15 after the 30 min drive.
    # Monday is off unless a shift is given.
    ("schedule", {"label": "Work", "kind": "work", "days": ["tue"], "start": "17:00", "end": "22:45",
                  "location": WORK, "commute_minutes": 30}),
    ("schedule", {"label": "Work", "kind": "work", "days": ["fri", "sat"], "start": "16:00", "end": "22:45",
                  "location": WORK, "commute_minutes": 30}),
    ("schedule", {"label": "Work", "kind": "work", "days": ["sun"], "start": "15:00", "end": "22:45",
                  "location": WORK, "commute_minutes": 30}),
    # Up at 6:15 to leave at 7:00; home ~11:15 most nights -> wind down, lights out 11:45
    ("sleep", {"wake": "06:15", "bed": "23:45"}),
    # Gym time alternates YMCA / HotWorx; soccer goes before the gym when there's time (60 min: default)
    ("gym", {"name": "YMCA", "location": None, "session_minutes": None, "travel_minutes": None,
             "alternate_gym": "HotWorx", "soccer_minutes": 60}),
    # $19/hr x ~26 hrs (Tue 5.5, Fri 6.5, Sat 6.5, Sun 7.5 to ~10:30) = $494/week before taxes (estimate)
    ("income", {"amount": 494.0, "period": "week", "source": "Uncle June's / T-Rex Barbecue ($19/hr, ~26 hrs)"}),
    ("expense", {"name": "Car payment (gas not included)", "amount": 215.85, "period": "week", "category": "transport"}),
    ("goal", {"area": "health", "text": "Best version of myself in 90 days - health is the core",
              "target": "90 days", "workouts_per_week": None}),
    ("goal", {"area": "health", "text": "Quit smoking", "target": None, "workouts_per_week": None}),
    ("goal", {"area": "money", "text": "Best version of myself in 90 days - money is the core",
              "target": "90 days; savings goal to set during onboarding", "workouts_per_week": None}),
    ("goal", {"area": "money", "text": "Stop spending money I don't need to spend", "target": None, "workouts_per_week": None}),
    ("note", {"text": "Age 18. Senior at Richmond Hill High School, Richmond Hill, GA (Bryan County School District, 2026-2027 calendar)."}),
    ("note", {"text": "Work: Uncle June's and T-Rex Barbecue in Savannah (owned by Reid Henninger), about 30 min away. $19/hr. Mondays only if given a shift."}),
    ("note", {"text": "1st semester ends 2026-12-18; 2nd semester begins 2027-01-05."}),
    ("note", {"text": "Memberships: YMCA, HotWorx (sauna and perks), Costco. I don't pay for HotWorx, YMCA or groceries."}),
]


def seed(db: DB, today: date | None = None) -> None:
    for category, data in SEED_FACTS:
        db.add_fact(category, data, origin="seed")
    for label, start, end in NO_SCHOOL:
        db.add_fact("no_school", {"label": label, "start_date": start, "end_date": end}, origin="seed")
