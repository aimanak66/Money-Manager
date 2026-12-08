"""Pure business logic for financial summaries, filtering, and analytics."""

from __future__ import annotations

import calendar
import datetime
from typing import Dict, Optional, Tuple

import pandas as pd

DEFAULT_BUDGET_LIMIT = 1500.00
DEFAULT_OVERLAY = 0.65

CATEGORY_ICONS: Dict[str, str] = {
    "Food & Dining": "🍔 Food & Dining",
    "Rent & Loans": "🏠 Rent & Loans",
    "Utilities & Bills": "💡 Utilities & Bills",
    "Transportation": "🚗 Transportation",
    "Entertainment": "🎬 Entertainment",
    "Healthcare": "💊 Healthcare",
    "Shopping": "🛍️ Shopping",
    "Others": "📦 Others",
}

EXPENSE_CATEGORIES = list(CATEGORY_ICONS.values())

INCOME_CATEGORIES = [
    "💵 Income: Salary",
    "💵 Income: Side Hustle",
    "💵 Income: Bonus / Dividend",
    "💵 Income: Others",
]

EXPENSE_COLUMNS = ["Date", "Category", "Amount (RM)", "Note", "Receipt"]
WEEKDAY_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def format_category_icon(category: object) -> str:
    """Standardize category text with its matching icon prefix."""
    cat_str = str(category or "").strip()
    for key, label in CATEGORY_ICONS.items():
        if key in cat_str:
            return label
    return cat_str


def split_income_expenses(
    df_all: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Split combined transaction records into separate income and expense tables."""
    if df_all.empty or "Category" not in df_all.columns:
        empty = pd.DataFrame(columns=EXPENSE_COLUMNS)
        return empty.copy(), empty.copy()

    mask_income = df_all["Category"].astype(str).str.startswith("💵 Income")
    return df_all[mask_income].copy(), df_all[~mask_income].copy()


def _sum_for_month(df: pd.DataFrame, target_month: str) -> float:
    if df.empty or "Date" not in df.columns or "Amount (RM)" not in df.columns:
        return 0.0
    temp = df.copy()
    temp["Amount (RM)"] = pd.to_numeric(temp["Amount (RM)"], errors="coerce").fillna(0.0)
    temp["Month"] = pd.to_datetime(temp["Date"], errors="coerce").dt.to_period("M").astype(str)
    return float(temp.loc[temp["Month"] == target_month, "Amount (RM)"].sum())


def compute_financial_summary(
    df_expenses: pd.DataFrame,
    df_income: pd.DataFrame,
    df_savings: pd.DataFrame,
    df_debts: pd.DataFrame,
    current_month: str,
) -> Dict[str, float]:
    """Compute core KPI metrics for the dashboard home screen."""
    total_savings = (
        float(pd.to_numeric(df_savings["Savings Amount (RM)"], errors="coerce").fillna(0.0).sum())
        if not df_savings.empty and "Savings Amount (RM)" in df_savings.columns
        else 0.0
    )
    total_debts = (
        float(pd.to_numeric(df_debts["Debt Amount (RM)"], errors="coerce").fillna(0.0).sum())
        if not df_debts.empty and "Debt Amount (RM)" in df_debts.columns
        else 0.0
    )
    monthly_expenses = _sum_for_month(df_expenses, current_month)
    monthly_income = _sum_for_month(df_income, current_month)

    return {
        "total_savings": total_savings,
        "total_debts": total_debts,
        "net_worth": total_savings - total_debts,
        "monthly_income": monthly_income,
        "monthly_expenses": monthly_expenses,
        "net_cashflow": monthly_income - monthly_expenses,
    }


def compute_budget_status(
    monthly_expenses: float, budget_limit: float
) -> Dict[str, object]:
    """Calculate budget utilization percentage and status tier."""
    pct = (monthly_expenses / budget_limit) * 100.0 if budget_limit > 0 else 0.0
    remaining = budget_limit - monthly_expenses
    if pct >= 100.0:
        status = "over"
    elif pct >= 80.0:
        status = "warning"
    else:
        status = "safe"
    return {"pct": pct, "remaining": remaining, "status": status}


def compute_daily_safe_to_spend(
    remaining_budget: float, today: Optional[datetime.date] = None
) -> Dict[str, object]:
    """Calculate how much can safely be spent per day for the rest of the month."""
    ref_date = today or datetime.date.today()
    days_in_month = calendar.monthrange(ref_date.year, ref_date.month)[1]
    days_left = max(days_in_month - ref_date.day + 1, 1)
    daily_limit = max(float(remaining_budget), 0.0) / days_left
    return {"daily_limit": daily_limit, "days_left": days_left}


def get_recent_transactions(df_all: pd.DataFrame, limit: int = 5) -> pd.DataFrame:
    """Return the most recent transactions sorted by latest date and entry order."""
    if df_all.empty:
        return pd.DataFrame(columns=["Date", "Category", "Amount (RM)", "Note"])

    recent = df_all.copy()
    recent["Category"] = recent["Category"].apply(format_category_icon)
    recent["_sort_date"] = pd.to_datetime(recent["Date"], errors="coerce")
    recent["_row_order"] = range(len(recent))
    recent = recent.sort_values(
        by=["_sort_date", "_row_order"], ascending=[False, False], na_position="last"
    ).head(limit)
    return recent[["Date", "Category", "Amount (RM)", "Note"]].reset_index(drop=True)


def filter_transactions(
    df_all: pd.DataFrame,
    month: str = "All",
    tx_type: str = "All",
    category: str = "All",
    search_query: str = "",
) -> pd.DataFrame:
    """Filter transaction history safely without mutating the source DataFrame."""
    if df_all.empty:
        return df_all.copy()

    filtered = df_all.copy()
    filtered["Category"] = filtered["Category"].apply(format_category_icon)
    filtered["_month"] = (
        pd.to_datetime(filtered["Date"], errors="coerce").dt.to_period("M").astype(str)
    )

    if month != "All":
        filtered = filtered[filtered["_month"] == month]

    if tx_type == "Income":
        filtered = filtered[filtered["Category"].astype(str).str.startswith("💵 Income")]
    elif tx_type == "Expense":
        filtered = filtered[~filtered["Category"].astype(str).str.startswith("💵 Income")]

    if category != "All":
        filtered = filtered[filtered["Category"] == category]

    query = search_query.strip().lower()
    if query:
        note_match = filtered["Note"].fillna("").astype(str).str.lower().str.contains(query, regex=False)
        cat_match = filtered["Category"].fillna("").astype(str).str.lower().str.contains(query, regex=False)
        filtered = filtered[note_match | cat_match]

    return filtered.drop(columns=["_month"], errors="ignore")


def build_category_breakdown(
    df_expenses: pd.DataFrame, selected_month: str
) -> pd.DataFrame:
    """Aggregate expenses by category for a given YYYY-MM month."""
    if df_expenses.empty:
        return pd.DataFrame(columns=["Category", "Amount (RM)", "Share (%)"])

    temp = df_expenses.copy()
    temp["Category"] = temp["Category"].apply(format_category_icon)
    temp["Amount (RM)"] = pd.to_numeric(temp["Amount (RM)"], errors="coerce").fillna(0.0)
    temp["Month"] = pd.to_datetime(temp["Date"], errors="coerce").dt.to_period("M").astype(str)
    temp = temp[temp["Month"] == selected_month]

    if temp.empty:
        return pd.DataFrame(columns=["Category", "Amount (RM)", "Share (%)"])

    summary = (
        temp.groupby("Category", as_index=False)["Amount (RM)"]
        .sum()
        .sort_values(by="Amount (RM)", ascending=False)
    )
    total = summary["Amount (RM)"].sum()
    summary["Share (%)"] = (summary["Amount (RM)"] / total * 100.0).round(1) if total > 0 else 0.0
    return summary


def build_monthly_cashflow_trend(
    df_expenses: pd.DataFrame, df_income: pd.DataFrame
) -> pd.DataFrame:
    """Build a monthly comparison table of total income vs total expenses."""
    def _monthly_agg(df: pd.DataFrame, col_name: str) -> pd.DataFrame:
        if df.empty or "Date" not in df.columns:
            return pd.DataFrame(columns=["Month", col_name])
        temp = df.copy()
        temp["Amount (RM)"] = pd.to_numeric(temp["Amount (RM)"], errors="coerce").fillna(0.0)
        temp["Month"] = pd.to_datetime(temp["Date"], errors="coerce").dt.to_period("M").astype(str)
        temp = temp[temp["Month"] != "NaT"]
        if temp.empty:
            return pd.DataFrame(columns=["Month", col_name])
        return temp.groupby("Month", as_index=False)["Amount (RM)"].sum().rename(
            columns={"Amount (RM)": col_name}
        )

    exp_m = _monthly_agg(df_expenses, "Expenses (RM)")
    inc_m = _monthly_agg(df_income, "Income (RM)")
    merged = pd.merge(exp_m, inc_m, on="Month", how="outer").fillna(0.0)
    return merged.sort_values(by="Month").reset_index(drop=True)


def build_cumulative_spending(
    df_expenses: pd.DataFrame, selected_month: str
) -> pd.DataFrame:
    """Build daily and cumulative spending from Day 1 through the selected month."""
    if df_expenses.empty:
        return pd.DataFrame(columns=["Day", "Daily (RM)", "Cumulative (RM)"])

    try:
        period = pd.Period(selected_month, freq="M")
        days_in_month = period.days_in_month
    except Exception:
        return pd.DataFrame(columns=["Day", "Daily (RM)", "Cumulative (RM)"])

    temp = df_expenses.copy()
    temp["Amount (RM)"] = pd.to_numeric(temp["Amount (RM)"], errors="coerce").fillna(0.0)
    temp["_dt"] = pd.to_datetime(temp["Date"], errors="coerce")
    temp["Month"] = temp["_dt"].dt.to_period("M").astype(str)
    temp = temp[temp["Month"] == selected_month]

    if temp.empty:
        return pd.DataFrame(columns=["Day", "Daily (RM)", "Cumulative (RM)"])

    temp["Day"] = temp["_dt"].dt.day
    daily = temp.groupby("Day", as_index=False)["Amount (RM)"].sum().rename(
        columns={"Amount (RM)": "Daily (RM)"}
    )

    today = datetime.date.today()
    max_day = today.day if selected_month == today.strftime("%Y-%m") else days_in_month
    max_day = max(max_day, int(daily["Day"].max()))

    full_days = pd.DataFrame({"Day": list(range(1, min(max_day, days_in_month) + 1))})
    merged = pd.merge(full_days, daily, on="Day", how="left").fillna(0.0)
    merged["Cumulative (RM)"] = merged["Daily (RM)"].cumsum()
    return merged


def build_weekday_spending(
    df_expenses: pd.DataFrame, selected_month: str
) -> pd.DataFrame:
    """Aggregate expenses by day of week (Mon-Sun) for the selected month."""
    if df_expenses.empty:
        return pd.DataFrame(columns=["Day", "Amount (RM)"])

    temp = df_expenses.copy()
    temp["Amount (RM)"] = pd.to_numeric(temp["Amount (RM)"], errors="coerce").fillna(0.0)
    temp["_dt"] = pd.to_datetime(temp["Date"], errors="coerce")
    temp["Month"] = temp["_dt"].dt.to_period("M").astype(str)
    temp = temp[temp["Month"] == selected_month]

    if temp.empty:
        return pd.DataFrame(columns=["Day", "Amount (RM)"])

    temp["Day"] = temp["_dt"].dt.day_name().str[:3]
    grouped = temp.groupby("Day", as_index=False)["Amount (RM)"].sum()
    base = pd.DataFrame({"Day": WEEKDAY_ORDER})
    return pd.merge(base, grouped, on="Day", how="left").fillna(0.0)


def build_mom_category_comparison(
    df_expenses: pd.DataFrame, selected_month: str
) -> Tuple[pd.DataFrame, str]:
    """Compare spending per category between selected_month and the previous month."""
    try:
        prev_month = str(pd.Period(selected_month, freq="M") - 1)
    except Exception:
        return pd.DataFrame(columns=["Category", "Current (RM)", "Previous (RM)"]), ""

    if df_expenses.empty:
        return pd.DataFrame(columns=["Category", "Current (RM)", "Previous (RM)"]), prev_month

    temp = df_expenses.copy()
    temp["Category"] = temp["Category"].apply(format_category_icon)
    temp["Amount (RM)"] = pd.to_numeric(temp["Amount (RM)"], errors="coerce").fillna(0.0)
    temp["Month"] = pd.to_datetime(temp["Date"], errors="coerce").dt.to_period("M").astype(str)

    curr_df = (
        temp[temp["Month"] == selected_month]
        .groupby("Category", as_index=False)["Amount (RM)"]
        .sum()
        .rename(columns={"Amount (RM)": "Current (RM)"})
    )
    prev_df = (
        temp[temp["Month"] == prev_month]
        .groupby("Category", as_index=False)["Amount (RM)"]
        .sum()
        .rename(columns={"Amount (RM)": "Previous (RM)"})
    )

    merged = pd.merge(curr_df, prev_df, on="Category", how="outer").fillna(0.0)
    merged = merged.sort_values(by="Current (RM)", ascending=True).reset_index(drop=True)
    return merged, prev_month


def build_savings_allocation(df_savings: pd.DataFrame) -> pd.DataFrame:
    """Compute savings distribution percentage across platforms."""
    if df_savings.empty or "Platform" not in df_savings.columns:
        return pd.DataFrame(columns=["Platform", "Balance (RM)", "Share (%)"])

    temp = df_savings.copy()
    temp["Balance (RM)"] = pd.to_numeric(temp["Savings Amount (RM)"], errors="coerce").fillna(0.0)
    temp = temp[temp["Balance (RM)"] > 0]
    if temp.empty:
        return pd.DataFrame(columns=["Platform", "Balance (RM)", "Share (%)"])

    grouped = (
        temp.groupby("Platform", as_index=False)["Balance (RM)"]
        .sum()
        .sort_values(by="Balance (RM)", ascending=False)
    )
    total = grouped["Balance (RM)"].sum()
    grouped["Share (%)"] = (grouped["Balance (RM)"] / total * 100.0).round(1) if total > 0 else 0.0
    return grouped
