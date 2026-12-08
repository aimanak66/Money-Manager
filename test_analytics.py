"""Unit tests for analytics.py business logic (run with: pytest test_analytics.py)."""

import pandas as pd
from analytics import (
    compute_budget_status,
    compute_financial_summary,
    filter_transactions,
    split_income_expenses,
)


def test_split_income_and_expenses():
    df = pd.DataFrame(
        [
            {"Date": "2026-12-01", "Category": "💵 Income: Salary", "Amount (RM)": 3500.0, "Note": "Dec", "Receipt": ""},
            {"Date": "2026-12-02", "Category": "🍔 Food & Dining", "Amount (RM)": 25.5, "Note": "Lunch", "Receipt": ""},
        ]
    )
    inc, exp = split_income_expenses(df)
    assert len(inc) == 1
    assert len(exp) == 1
    assert float(exp.iloc[0]["Amount (RM)"]) == 25.5


def test_compute_financial_summary_and_empty_tables():
    empty = pd.DataFrame()
    result = compute_financial_summary(empty, empty, empty, empty, "2026-12")
    assert result["net_worth"] == 0.0
    assert result["net_cashflow"] == 0.0


def test_compute_budget_status_thresholds():
    assert compute_budget_status(500.0, 1000.0)["status"] == "safe"
    assert compute_budget_status(850.0, 1000.0)["status"] == "warning"
    assert compute_budget_status(1200.0, 1000.0)["status"] == "over"
    assert compute_budget_status(100.0, 0.0)["pct"] == 0.0


def test_filter_transactions_by_keyword():
    df = pd.DataFrame(
        [
            {"Date": "2026-12-02", "Category": "🍔 Food & Dining", "Amount (RM)": 15.0, "Note": "Nasi Lemak", "Receipt": ""},
            {"Date": "2026-12-03", "Category": "🚗 Transportation", "Amount (RM)": 40.0, "Note": "Petrol", "Receipt": ""},
        ]
    )
    filtered = filter_transactions(df, search_query="nasi")
    assert len(filtered) == 1
    assert filtered.iloc[0]["Note"] == "Nasi Lemak"
