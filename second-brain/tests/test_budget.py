from datetime import date

import pytest

from secondbrain.budget import fallback_money_move, monthly, summarize

INCOME = [{"amount": 300.0, "period": "week", "source": "job"}]
EXPENSES = [{"name": "Rent", "amount": 500.0, "period": "month", "category": "housing"},
            {"name": "Phone", "amount": 40.0, "period": "month", "category": "bills"}]
SAVINGS = {"amount": 200.0, "period": "month"}
WED = date(2026, 12, 2)  # a Wednesday; week starts Mon 2026-11-30


def test_monthly_normalization():
    assert monthly(300, "week") == pytest.approx(1300.0)
    assert monthly(600, "biweek") == pytest.approx(1300.0)
    assert monthly(1200, "year") == pytest.approx(100.0)


def test_summary_core_numbers():
    s = summarize(INCOME, EXPENSES, SAVINGS, [], WED)
    assert s["monthly_income"] == 1300.00
    assert s["monthly_fixed"] == 540.00
    assert s["monthly_free"] == 560.00
    assert s["weekly_allowance"] == pytest.approx(129.23, abs=0.01)
    assert s["savings_rate"] == pytest.approx(15.38, abs=0.01)
    assert s["days_elapsed"] == 3
    assert s["flags"] == []


def test_spending_only_counts_current_week():
    logs = [
        {"type": "spend", "date": "2026-11-29", "amount": 999.0, "category": "other"},  # last Sunday
        {"type": "spend", "date": "2026-11-30", "amount": 20.0, "category": "food"},
        {"type": "spend", "date": "2026-12-02", "amount": 15.5, "category": "takeout"},
        {"type": "workout", "date": "2026-12-01", "amount": None},
    ]
    s = summarize(INCOME, EXPENSES, SAVINGS, logs, WED)
    assert s["week_spent"] == 35.5
    assert s["food_spent_week"] == 35.5


def test_ahead_of_pace_flag():
    logs = [{"type": "spend", "date": "2026-12-01", "amount": 80.0, "category": "other"}]
    s = summarize(INCOME, EXPENSES, SAVINGS, logs, WED)  # pace limit = 129.23*3/7 = 55.38
    assert s["pace_limit"] == pytest.approx(55.38, abs=0.01)
    assert any("Ahead of pace" in f for f in s["flags"])
    assert "Keep today's spending under" in fallback_money_move(s)


def test_overspending_flag():
    logs = [{"type": "spend", "date": "2026-12-01", "amount": 150.0, "category": "other"}]
    s = summarize(INCOME, EXPENSES, SAVINGS, logs, WED)
    assert any("Over budget this week" in f for f in s["flags"])
    assert s["week_remaining"] < 0
    assert "No-spend day" in fallback_money_move(s)


def test_plan_that_cannot_balance():
    s = summarize(INCOME, EXPENSES + [{"name": "Car", "amount": 900.0, "period": "month", "category": "car"}], SAVINGS, [], WED)
    assert s["monthly_free"] == -340.0
    assert s["weekly_allowance"] == 0
    assert any("short $340.00/month" in f for f in s["flags"])


def test_food_budget_and_unpriced_flags():
    logs = [{"type": "spend", "date": "2026-12-01", "amount": 45.0, "category": "takeout"},
            {"type": "spend", "date": "2026-12-02", "amount": None, "category": "food"}]
    s = summarize(INCOME, EXPENSES, SAVINGS, logs, WED, food_budget_per_week=40.0)
    assert any("Food spending $45.00" in f for f in s["flags"])
    assert any("no amount" in f for f in s["flags"])


def test_no_income():
    s = summarize([], EXPENSES, None, [], WED)
    assert s["flags"][0].startswith("No income")
    assert "income" in fallback_money_move(s)
