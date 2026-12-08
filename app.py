"""Money Manager — Personal Finance Dashboard (Streamlit + Google Sheets + Google Drive)."""

from __future__ import annotations

import base64
import datetime
import hmac
import time

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics import (
    DEFAULT_BUDGET_LIMIT,
    DEFAULT_OVERLAY,
    EXPENSE_CATEGORIES,
    EXPENSE_COLUMNS,
    INCOME_CATEGORIES,
    build_category_breakdown,
    build_cumulative_spending,
    build_mom_category_comparison,
    build_monthly_cashflow_trend,
    build_savings_allocation,
    build_weekday_spending,
    compute_budget_status,
    compute_daily_safe_to_spend,
    compute_financial_summary,
    filter_transactions,
    format_category_icon,
    get_recent_transactions,
    split_income_expenses,
)
from services import (
    fetch_image_as_data_uri,
    get_gsheets_connection,
    load_worksheet,
    prepare_image_bytes,
    save_worksheet,
    upload_bytes_to_drive,
)
from styles import COLORS, apply_custom_background, inject_base_styles, render_kpi_card

# 1. Page configuration must be the first Streamlit command
st.set_page_config(page_title="Money Manager", page_icon="💰", layout="wide")
inject_base_styles()

PLOTLY_CONFIG = {"displayModeBar": False}


# 2. Authentication
def check_password() -> None:
    """Require PIN authentication configured in Streamlit Secrets."""
    secret_pin = st.secrets.get("password")
    if not secret_pin:
        st.error("Security configuration missing: set 'password' in Streamlit Cloud Secrets.")
        st.stop()

    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False

    if not st.session_state["authenticated"]:
        st.markdown(
            """
            <div class="login-card">
                <div class="login-title">💰 Money Manager</div>
                <div class="login-subtitle">Enter your security PIN to continue</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        _, center_col, _ = st.columns([1, 2, 1])
        with center_col:
            with st.form("pin_login_form", clear_on_submit=True):
                pin_input = st.text_input(
                    "PIN",
                    type="password",
                    label_visibility="collapsed",
                    placeholder="Enter your PIN",
                )
                submitted = st.form_submit_button("Unlock App", use_container_width=True, type="primary")
                if submitted:
                    if hmac.compare_digest(str(pin_input), str(secret_pin)):
                        st.session_state["authenticated"] = True
                        st.rerun()
                    else:
                        st.error("Invalid PIN. Access denied.")
        st.stop()


check_password()

# 3. Load Data from Google Sheets
conn = get_gsheets_connection()
df_all_records = load_worksheet(conn, "Expenses", EXPENSE_COLUMNS)
df_savings = load_worksheet(conn, "Savings", ["Platform", "Savings Amount (RM)"])
df_debts = load_worksheet(conn, "Debts", ["Debt Name", "Debt Amount (RM)"])
df_goals = load_worksheet(conn, "Goals", ["Goal Name", "Target (RM)", "Current (RM)"])
df_budget = load_worksheet(conn, "Budget", ["Budget Limit (RM)"])
df_settings = load_worksheet(conn, "Settings", ["Background URL", "Overlay"])

# Parse saved settings
saved_bg_url = ""
saved_overlay = DEFAULT_OVERLAY
if not df_settings.empty:
    raw_url = str(df_settings.iloc[0].get("Background URL", "") or "").strip()
    if raw_url and raw_url.lower() != "nan":
        saved_bg_url = raw_url
    val_ov = pd.to_numeric(df_settings.iloc[0].get("Overlay", DEFAULT_OVERLAY), errors="coerce")
    if pd.notna(val_ov):
        saved_overlay = float(val_ov)

current_budget_limit = DEFAULT_BUDGET_LIMIT
if not df_budget.empty and "Budget Limit (RM)" in df_budget.columns:
    val_budget = pd.to_numeric(df_budget.iloc[0]["Budget Limit (RM)"], errors="coerce")
    if pd.notna(val_budget) and float(val_budget) > 0:
        current_budget_limit = float(val_budget)

df_income, df_expenses = split_income_expenses(df_all_records)
current_month = datetime.date.today().strftime("%Y-%m")
summary = compute_financial_summary(
    df_expenses, df_income, df_savings, df_debts, current_month
)
budget_info = compute_budget_status(summary["monthly_expenses"], current_budget_limit)


# 4. Quick-Add Modal Dialog
@st.dialog("New Transaction")
def quick_add_modal() -> None:
    tx_type = st.radio("Transaction Type", ["Expense", "Income"], horizontal=True)
    col1, col2 = st.columns(2)
    tx_date = col1.date_input("Date", datetime.date.today())
    tx_amt = col2.number_input("Amount (RM)", min_value=0.01, step=1.0, format="%.2f")

    if tx_type == "Expense":
        tx_cat = st.selectbox("Category", EXPENSE_CATEGORIES)
    else:
        tx_cat = st.selectbox("Source", INCOME_CATEGORIES)

    tx_note = st.text_input("Note", placeholder="e.g., Lunch, Groceries, Grab")

    receipt_file = None
    with st.expander("Attach Receipt (Optional)"):
        r_tab1, r_tab2 = st.tabs(["Upload / HD Camera", "Quick Snap"])
        with r_tab1:
            up_file = st.file_uploader(
                "Choose photo or use phone HD camera",
                type=["jpg", "jpeg", "png", "webp"],
                key="modal_receipt_upload",
            )
        with r_tab2:
            cam_file = st.camera_input("Snap receipt", key="modal_receipt_cam")
        receipt_file = up_file if up_file is not None else cam_file

    if st.button("Save Transaction", use_container_width=True, type="primary"):
        receipt_url = ""
        if receipt_file is not None:
            file_bytes, mime_type, err = prepare_image_bytes(receipt_file, compress=False)
            if err:
                st.error(err)
                return
            with st.spinner("Uploading HD receipt to Google Drive..."):
                receipt_url, up_err = upload_bytes_to_drive(file_bytes, mime_type, prefix="receipt")
                if up_err:
                    st.error(up_err)
                    return

        new_row = pd.DataFrame(
            [
                {
                    "Date": str(tx_date),
                    "Category": tx_cat,
                    "Amount (RM)": tx_amt,
                    "Note": tx_note,
                    "Receipt": receipt_url,
                }
            ]
        )
        updated_records = pd.concat([df_all_records, new_row], ignore_index=True)
        ok, err_msg = save_worksheet(conn, updated_records, "Expenses")
        if ok:
            st.success("Transaction saved.")
            time.sleep(0.6)
            st.rerun()
        else:
            st.error(err_msg)


# 5. Sidebar Management Menu
st.sidebar.header("Management")
menu = st.sidebar.selectbox(
    "Select Action",
    [
        "Add Expense",
        "Add Income",
        "Manage Savings",
        "Manage Debts",
        "Manage Goals",
        "Set Monthly Budget",
        "Customize Background",
    ],
)

active_bg_source = fetch_image_as_data_uri(saved_bg_url) if saved_bg_url else ""
active_overlay = saved_overlay

if menu == "Add Expense":
    exp_date = st.sidebar.date_input("Date", datetime.date.today())
    exp_cat = st.sidebar.selectbox("Category", EXPENSE_CATEGORIES)
    exp_amt = st.sidebar.number_input("Amount (RM)", min_value=0.01, step=1.0, format="%.2f")
    exp_note = st.sidebar.text_input("Note", placeholder="e.g., Lunch")
    exp_receipt = st.sidebar.file_uploader(
        "Attach Receipt (Optional)",
        type=["jpg", "jpeg", "png", "webp"],
        key="sidebar_receipt_upload",
    )

    if st.sidebar.button("Save Expense", use_container_width=True, type="primary"):
        receipt_url = ""
        upload_ok = True
        if exp_receipt is not None:
            file_bytes, mime_type, err = prepare_image_bytes(exp_receipt, compress=False)
            if err:
                st.sidebar.error(err)
                upload_ok = False
            else:
                with st.sidebar:
                    with st.spinner("Uploading receipt..."):
                        receipt_url, up_err = upload_bytes_to_drive(file_bytes, mime_type, prefix="receipt")
                        if up_err:
                            st.sidebar.error(up_err)
                            upload_ok = False

        if upload_ok:
            new_row = pd.DataFrame(
                [
                    {
                        "Date": str(exp_date),
                        "Category": exp_cat,
                        "Amount (RM)": exp_amt,
                        "Note": exp_note,
                        "Receipt": receipt_url,
                    }
                ]
            )
            ok, err_msg = save_worksheet(
                conn, pd.concat([df_all_records, new_row], ignore_index=True), "Expenses"
            )
            if ok:
                st.sidebar.success("Expense saved.")
                time.sleep(0.8)
                st.rerun()
            else:
                st.sidebar.error(err_msg)

elif menu == "Add Income":
    inc_date = st.sidebar.date_input("Date", datetime.date.today())
    inc_source = st.sidebar.selectbox("Income Source", INCOME_CATEGORIES)
    inc_amt = st.sidebar.number_input("Amount (RM)", min_value=0.01, step=10.0, format="%.2f")
    inc_note = st.sidebar.text_input("Note", placeholder="e.g., Monthly Salary")

    if st.sidebar.button("Save Income", use_container_width=True, type="primary"):
        new_row = pd.DataFrame(
            [
                {
                    "Date": str(inc_date),
                    "Category": inc_source,
                    "Amount (RM)": inc_amt,
                    "Note": inc_note,
                    "Receipt": "",
                }
            ]
        )
        ok, err_msg = save_worksheet(
            conn, pd.concat([df_all_records, new_row], ignore_index=True), "Expenses"
        )
        if ok:
            st.sidebar.success("Income recorded.")
            time.sleep(0.8)
            st.rerun()
        else:
            st.sidebar.error(err_msg)

elif menu == "Manage Savings":
    platform_list = ["+ Add New Platform"] + (
        df_savings["Platform"].dropna().unique().tolist() if not df_savings.empty else []
    )
    sel_p = st.sidebar.selectbox("Select Platform", platform_list)

    if sel_p == "+ Add New Platform":
        platform = st.sidebar.text_input("New Platform Name", placeholder="e.g., ASB").strip()
        init_val = 0.0
    else:
        platform = sel_p
        init_val = float(
            pd.to_numeric(
                df_savings.loc[df_savings["Platform"] == platform, "Savings Amount (RM)"].values[0],
                errors="coerce",
            )
            or 0.0
        )

    sav_amt = st.sidebar.number_input("Current Balance (RM)", min_value=0.0, value=init_val, step=10.0, format="%.2f")
    st.sidebar.caption("Tip: Set to 0.00 to remove this platform.")

    if st.sidebar.button("Update Savings", use_container_width=True, type="primary"):
        if not platform:
            st.sidebar.warning("Please enter a platform name.")
        else:
            updated = df_savings.copy()
            if not updated.empty and platform in updated["Platform"].values:
                updated.loc[updated["Platform"] == platform, "Savings Amount (RM)"] = sav_amt
            else:
                updated = pd.concat(
                    [updated, pd.DataFrame([{"Platform": platform, "Savings Amount (RM)": sav_amt}])],
                    ignore_index=True,
                )
            updated = updated[pd.to_numeric(updated["Savings Amount (RM)"], errors="coerce").fillna(0) > 0]
            ok, err_msg = save_worksheet(conn, updated, "Savings")
            if ok:
                st.sidebar.success("Savings updated.")
                time.sleep(0.8)
                st.rerun()
            else:
                st.sidebar.error(err_msg)

elif menu == "Manage Debts":
    debt_list = ["+ Add New Debt"] + (
        df_debts["Debt Name"].dropna().unique().tolist() if not df_debts.empty else []
    )
    sel_d = st.sidebar.selectbox("Select Debt", debt_list)

    if sel_d == "+ Add New Debt":
        debt_name = st.sidebar.text_input("New Debt Name", placeholder="e.g., Car Loan").strip()
        init_debt = 0.0
    else:
        debt_name = sel_d
        init_debt = float(
            pd.to_numeric(
                df_debts.loc[df_debts["Debt Name"] == debt_name, "Debt Amount (RM)"].values[0],
                errors="coerce",
            )
            or 0.0
        )

    debt_amt = st.sidebar.number_input("Remaining Balance (RM)", min_value=0.0, value=init_debt, step=10.0, format="%.2f")
    st.sidebar.caption("Tip: Set to 0.00 once fully paid off.")

    if st.sidebar.button("Update Debt", use_container_width=True, type="primary"):
        if not debt_name:
            st.sidebar.warning("Please enter a debt name.")
        else:
            updated = df_debts.copy()
            if not updated.empty and debt_name in updated["Debt Name"].values:
                updated.loc[updated["Debt Name"] == debt_name, "Debt Amount (RM)"] = debt_amt
            else:
                updated = pd.concat(
                    [updated, pd.DataFrame([{"Debt Name": debt_name, "Debt Amount (RM)": debt_amt}])],
                    ignore_index=True,
                )
            updated = updated[pd.to_numeric(updated["Debt Amount (RM)"], errors="coerce").fillna(0) > 0]
            ok, err_msg = save_worksheet(conn, updated, "Debts")
            if ok:
                st.sidebar.success("Debt updated.")
                time.sleep(0.8)
                st.rerun()
            else:
                st.sidebar.error(err_msg)

elif menu == "Manage Goals":
    goal_list = ["+ Add New Goal"] + (
        df_goals["Goal Name"].dropna().unique().tolist() if not df_goals.empty else []
    )
    sel_g = st.sidebar.selectbox("Select Goal", goal_list)

    if sel_g == "+ Add New Goal":
        goal_name = st.sidebar.text_input("New Goal Name", placeholder="e.g., Emergency Fund").strip()
        init_target, init_curr = 1000.0, 0.0
    else:
        goal_name = sel_g
        row_g = df_goals.loc[df_goals["Goal Name"] == goal_name].iloc[0]
        init_target = float(pd.to_numeric(row_g.get("Target (RM)", 1000.0), errors="coerce") or 1000.0)
        init_curr = float(pd.to_numeric(row_g.get("Current (RM)", 0.0), errors="coerce") or 0.0)

    target_amt = st.sidebar.number_input("Target Amount (RM)", min_value=1.0, value=init_target, step=50.0, format="%.2f")
    curr_amt = st.sidebar.number_input("Saved So Far (RM)", min_value=0.0, value=init_curr, step=10.0, format="%.2f")

    if st.sidebar.button("Save Goal", use_container_width=True, type="primary"):
        if not goal_name:
            st.sidebar.warning("Please enter a goal name.")
        else:
            updated = df_goals.copy()
            if not updated.empty and goal_name in updated["Goal Name"].values:
                updated.loc[updated["Goal Name"] == goal_name, ["Target (RM)", "Current (RM)"]] = [target_amt, curr_amt]
            else:
                updated = pd.concat(
                    [updated, pd.DataFrame([{"Goal Name": goal_name, "Target (RM)": target_amt, "Current (RM)": curr_amt}])],
                    ignore_index=True,
                )
            ok, err_msg = save_worksheet(conn, updated, "Goals")
            if ok:
                st.sidebar.success("Goal updated.")
                time.sleep(0.8)
                st.rerun()
            else:
                st.sidebar.error(err_msg)

    if sel_g != "+ Add New Goal":
        if st.sidebar.button("Delete Goal", use_container_width=True):
            updated = df_goals[df_goals["Goal Name"] != goal_name]
            ok, err_msg = save_worksheet(conn, updated, "Goals")
            if ok:
                st.sidebar.success("Goal deleted.")
                time.sleep(0.8)
                st.rerun()
            else:
                st.sidebar.error(err_msg)

elif menu == "Set Monthly Budget":
    new_budget = st.sidebar.number_input("Monthly Limit (RM)", min_value=10.0, value=current_budget_limit, step=50.0)
    if st.sidebar.button("Save Budget", use_container_width=True, type="primary"):
        ok, err_msg = save_worksheet(conn, pd.DataFrame([{"Budget Limit (RM)": new_budget}]), "Budget")
        if ok:
            st.sidebar.success("Budget updated.")
            time.sleep(0.8)
            st.rerun()
        else:
            st.sidebar.error(err_msg)

elif menu == "Customize Background":
    bg_mode = st.sidebar.radio("Source", ["Upload Photo", "Paste Google Drive Link"], horizontal=True)
    active_overlay = st.sidebar.slider(
        "Darkness Overlay (Readability)", min_value=0.0, max_value=0.90, value=saved_overlay, step=0.05
    )

    prepared_bg_bytes = None
    prepared_bg_mime = "image/jpeg"
    pasted_url = ""

    if bg_mode == "Upload Photo":
        bg_file = st.sidebar.file_uploader(
            "Background Photo", type=["jpg", "jpeg", "png", "webp"], key="bg_uploader"
        )
        if bg_file is not None:
            prepared_bg_bytes, prepared_bg_mime, img_err = prepare_image_bytes(bg_file, max_dim=1600, quality=80)
            if img_err:
                st.sidebar.error(img_err)
            elif prepared_bg_bytes is not None:
                b64_preview = base64.b64encode(prepared_bg_bytes).decode("utf-8")
                active_bg_source = f"data:{prepared_bg_mime};base64,{b64_preview}"
    else:
        pasted_url = st.sidebar.text_input(
            "Google Drive / Image URL",
            value=saved_bg_url,
            placeholder="https://drive.google.com/file/d/...",
        ).strip()
        if pasted_url:
            active_bg_source = fetch_image_as_data_uri(pasted_url)

    if st.sidebar.button("Save Background", use_container_width=True, type="primary"):
        new_bg_url = saved_bg_url
        upload_ok = True

        if bg_mode == "Upload Photo" and prepared_bg_bytes is not None:
            with st.sidebar:
                with st.spinner("Uploading background to Google Drive..."):
                    uploaded_url, up_err = upload_bytes_to_drive(
                        prepared_bg_bytes, prepared_bg_mime, prefix="background"
                    )
                    if up_err:
                        st.sidebar.error(up_err)
                        upload_ok = False
                    else:
                        new_bg_url = uploaded_url
        elif bg_mode == "Paste Google Drive Link":
            new_bg_url = pasted_url

        if upload_ok:
            ok, err_msg = save_worksheet(
                conn,
                pd.DataFrame([{"Background URL": new_bg_url, "Overlay": active_overlay}]),
                "Settings",
            )
            if ok:
                st.sidebar.success("Background saved.")
                time.sleep(0.8)
                st.rerun()
            else:
                st.sidebar.error(err_msg)

    if saved_bg_url:
        if st.sidebar.button("Reset to Default", use_container_width=True):
            ok, err_msg = save_worksheet(
                conn, pd.DataFrame([{"Background URL": "", "Overlay": DEFAULT_OVERLAY}]), "Settings"
            )
            if ok:
                st.sidebar.success("Background reset.")
                time.sleep(0.8)
                st.rerun()
            else:
                st.sidebar.error(err_msg)

# Lock App button at bottom of sidebar
st.sidebar.divider()
if st.sidebar.button("🔒 Lock App", use_container_width=True):
    st.session_state["authenticated"] = False
    st.rerun()

# Apply background & render header
apply_custom_background(active_bg_source, active_overlay)
st.markdown(
    '<div class="header-wrap"><div class="header-badge">💰 Money Manager</div></div>',
    unsafe_allow_html=True,
)

# 6. Main Navigation Tabs
tab_home, tab_tx, tab_analytics, tab_goals, tab_assets = st.tabs(
    ["Home", "History", "Analytics", "Goals", "Portfolio"]
)

# --- TAB 1: HOME ---
with tab_home:
    col_left, col_right = st.columns(2)
    with col_left:
        render_kpi_card("Total Savings", f"RM {summary['total_savings']:,.2f}")
        nw_color = COLORS["positive"] if summary["net_worth"] >= 0 else COLORS["negative"]
        render_kpi_card("Net Worth", f"RM {summary['net_worth']:,.2f}", nw_color)
        render_kpi_card(f"Expenses ({current_month})", f"RM {summary['monthly_expenses']:,.2f}", COLORS["expense"])

    with col_right:
        render_kpi_card("Total Debt", f"RM {summary['total_debts']:,.2f}")
        render_kpi_card(f"Income ({current_month})", f"RM {summary['monthly_income']:,.2f}", COLORS["income"])
        cf_color = COLORS["positive"] if summary["net_cashflow"] >= 0 else COLORS["negative"]
        render_kpi_card("Net Cashflow", f"RM {summary['net_cashflow']:,.2f}", cf_color)

    pct = budget_info["pct"]
    rem = budget_info["remaining"]
    if budget_info["status"] == "over":
        st.error(f"Over Budget: {pct:.1f}% (Exceeded by RM {abs(rem):,.2f})")
    elif budget_info["status"] == "warning":
        st.warning(f"Near Monthly Limit: {pct:.1f}% (Remaining: RM {rem:,.2f})")
    else:
        st.success(f"Budget On Track: {pct:.1f}% (Remaining: RM {rem:,.2f})")
    st.progress(min(pct / 100.0, 1.0))

    # Daily Safe-to-Spend Card
    daily_info = compute_daily_safe_to_spend(rem)
    daily_color = COLORS["positive"] if rem > 0 else COLORS["negative"]
    render_kpi_card(
        f"Daily Safe-to-Spend ({daily_info['days_left']} days left)",
        f"RM {daily_info['daily_limit']:,.2f} / day",
        daily_color,
    )

    if st.button("New Transaction", use_container_width=True, type="primary"):
        quick_add_modal()

    # Recent Activity (Last 5 Transactions)
    st.markdown(
        '<div class="section-banner" style="margin-top: 14px;">Recent Activity (Last 5)</div>',
        unsafe_allow_html=True,
    )
    recent_tx = get_recent_transactions(df_all_records, limit=5)
    if recent_tx.empty:
        st.info("No recent transactions yet.")
    else:
        st.dataframe(
            recent_tx,
            hide_index=True,
            use_container_width=True,
            column_config={
                "Date": "Date",
                "Category": "Category",
                "Amount (RM)": st.column_config.NumberColumn("Amount (RM)", format="RM %.2f"),
                "Note": "Note",
            },
        )

# --- TAB 2: HISTORY ---
with tab_tx:
    st.markdown('<div class="section-banner">Transaction History</div>', unsafe_allow_html=True)
    sub_view, sub_edit = st.tabs(["Search & Export", "Edit Records"])

    with sub_view:
        if df_all_records.empty:
            st.info("No transactions recorded yet. Click 'New Transaction' on Home to add one.")
        else:
            months_available = sorted(
                pd.to_datetime(df_all_records["Date"], errors="coerce")
                .dt.to_period("M")
                .dropna()
                .astype(str)
                .unique()
                .tolist(),
                reverse=True,
            )
            cats_available = sorted(
                df_all_records["Category"].apply(format_category_icon).dropna().unique().tolist()
            )

            f1, f2, f3, f4 = st.columns([1, 1, 1.2, 1.4])
            sel_m = f1.selectbox("Month", ["All"] + months_available, key="hist_month")
            sel_t = f2.selectbox("Type", ["All", "Expense", "Income"], key="hist_type")
            sel_c = f3.selectbox("Category", ["All"] + cats_available, key="hist_cat")
            search_q = f4.text_input("Search Note", placeholder="Keyword...", key="hist_search")

            df_filtered_tx = filter_transactions(df_all_records, sel_m, sel_t, sel_c, search_q)
            df_filtered_tx["Receipt"] = df_filtered_tx["Receipt"].fillna("").astype(str).replace("nan", "")

            total_shown = pd.to_numeric(df_filtered_tx["Amount (RM)"], errors="coerce").fillna(0.0).sum()
            m_col, d_col = st.columns([2, 1])
            m_col.caption(f"Showing **{len(df_filtered_tx)}** records | Total: **RM {total_shown:,.2f}**")
            d_col.download_button(
                "Export CSV",
                data=df_filtered_tx.to_csv(index=False).encode("utf-8"),
                file_name=f"money_manager_{sel_m}.csv",
                mime="text/csv",
                use_container_width=True,
            )

            st.dataframe(
                df_filtered_tx,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Date": "Date",
                    "Category": "Category",
                    "Amount (RM)": st.column_config.NumberColumn("Amount (RM)", format="RM %.2f"),
                    "Note": "Note",
                    "Receipt": st.column_config.LinkColumn("Receipt", display_text="View"),
                },
            )

    with sub_edit:
        st.caption("Edit or delete rows below, then click Save Changes. All records are shown to prevent accidental data loss.")
        df_edit_source = df_all_records.copy()
        if not df_edit_source.empty:
            df_edit_source["Category"] = df_edit_source["Category"].apply(format_category_icon)
            df_edit_source["Receipt"] = df_edit_source["Receipt"].fillna("").astype(str).replace("nan", "")

        edited_records = st.data_editor(
            df_edit_source,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "Date": "Date",
                "Category": "Category",
                "Amount (RM)": st.column_config.NumberColumn("Amount (RM)", format="RM %.2f"),
                "Note": "Note",
                "Receipt": st.column_config.LinkColumn("Receipt", display_text="View"),
            },
            key="editor_transactions",
        )
        if st.button("Save Changes", use_container_width=True, type="primary"):
            ok, err_msg = save_worksheet(conn, edited_records.dropna(how="all"), "Expenses")
            if ok:
                st.success("Records updated successfully.")
                time.sleep(0.8)
                st.rerun()
            else:
                st.error(err_msg)

# --- TAB 3: ANALYTICS (5 Smartphone-Friendly Interactive Charts) ---
with tab_analytics:
    st.markdown('<div class="section-banner">Spending Analytics</div>', unsafe_allow_html=True)
    if df_expenses.empty or "Date" not in df_expenses.columns:
        st.info("No expense data yet. Add your first expense to view analytics.")
    else:
        month_list = sorted(
            pd.to_datetime(df_expenses["Date"], errors="coerce")
            .dt.to_period("M")
            .dropna()
            .astype(str)
            .unique()
            .tolist(),
            reverse=True,
        )
        if not month_list:
            st.info("No valid date records available.")
        else:
            ctrl1, ctrl2 = st.columns([1, 1.4])
            sel_month = ctrl1.selectbox("Select Month", month_list, key="analytics_month")
            chart_view = ctrl2.selectbox(
                "Select Chart View",
                [
                    "Category Breakdown",
                    "Monthly Income vs Expenses",
                    "Budget Pace (Cumulative)",
                    "Spending by Day of Week",
                    "This Month vs Last Month",
                ],
                key="analytics_chart_view",
            )

            cat_sum = build_category_breakdown(df_expenses, sel_month)
            total_sel_month = float(cat_sum["Amount (RM)"].sum()) if not cat_sum.empty else 0.0
            render_kpi_card(f"Total Expenses ({sel_month})", f"RM {total_sel_month:,.2f}", COLORS["expense"])

            if chart_view == "Category Breakdown":
                if cat_sum.empty or total_sel_month <= 0:
                    st.info(f"No expenses recorded for {sel_month}.")
                else:
                    c_chart, c_table = st.columns([1.2, 1])
                    with c_chart:
                        fig_donut = px.pie(
                            cat_sum,
                            values="Amount (RM)",
                            names="Category",
                            hole=0.48,
                            color_discrete_sequence=px.colors.qualitative.Set2,
                        )
                        fig_donut.update_traces(
                            textposition="inside",
                            textinfo="percent",
                            hovertemplate="<b>%{label}</b><br>RM %{value:,.2f} (%{percent})<extra></extra>",
                        )
                        fig_donut.update_layout(
                            paper_bgcolor="rgba(15, 23, 42, 0.82)",
                            plot_bgcolor="rgba(0, 0, 0, 0)",
                            font=dict(color="#f8fafc", size=12),
                            margin=dict(t=20, b=20, l=10, r=10),
                            legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
                            height=340,
                        )
                        st.plotly_chart(fig_donut, use_container_width=True, config=PLOTLY_CONFIG)

                    with c_table:
                        st.dataframe(
                            cat_sum,
                            hide_index=True,
                            use_container_width=True,
                            column_config={
                                "Category": "Category",
                                "Amount (RM)": st.column_config.NumberColumn("Amount (RM)", format="RM %.2f"),
                                "Share (%)": st.column_config.NumberColumn("Share (%)", format="%.1f%%"),
                            },
                        )

            elif chart_view == "Monthly Income vs Expenses":
                trend_df = build_monthly_cashflow_trend(df_expenses, df_income)
                if trend_df.empty:
                    st.info("Not enough monthly history to display a trend yet.")
                else:
                    fig_trend = go.Figure()
                    fig_trend.add_trace(
                        go.Bar(
                            x=trend_df["Month"],
                            y=trend_df["Income (RM)"],
                            name="Income",
                            marker_color=COLORS["income"],
                            text=trend_df["Income (RM)"].apply(lambda v: f"RM {v:,.0f}" if v > 0 else ""),
                            textposition="outside",
                            textfont=dict(color="#f8fafc", size=11),
                            hovertemplate="Month: %{x}<br>Income: RM %{y:,.2f}<extra></extra>",
                        )
                    )
                    fig_trend.add_trace(
                        go.Bar(
                            x=trend_df["Month"],
                            y=trend_df["Expenses (RM)"],
                            name="Expenses",
                            marker_color=COLORS["expense"],
                            text=trend_df["Expenses (RM)"].apply(lambda v: f"RM {v:,.0f}" if v > 0 else ""),
                            textposition="outside",
                            textfont=dict(color="#f8fafc", size=11),
                            hovertemplate="Month: %{x}<br>Expenses: RM %{y:,.2f}<extra></extra>",
                        )
                    )
                    max_val = max(
                        float(trend_df["Income (RM)"].max()),
                        float(trend_df["Expenses (RM)"].max()),
                        1.0,
                    )
                    fig_trend.update_layout(
                        barmode="group",
                        bargap=0.25,
                        bargroupgap=0.1,
                        title=dict(text="Monthly Income vs Expenses", font=dict(color="#f8fafc", size=15)),
                        xaxis_title="",
                        yaxis_title="RM",
                        paper_bgcolor="rgba(15, 23, 42, 0.82)",
                        plot_bgcolor="rgba(0, 0, 0, 0)",
                        font=dict(color="#f8fafc", size=12),
                        xaxis=dict(type="category", fixedrange=True, gridcolor="rgba(148, 163, 184, 0.15)"),
                        yaxis=dict(fixedrange=True, range=[0, max_val * 1.2], gridcolor="rgba(148, 163, 184, 0.15)"),
                        margin=dict(t=50, b=30, l=15, r=15),
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                        height=340,
                    )
                    st.plotly_chart(fig_trend, use_container_width=True, config=PLOTLY_CONFIG)

            elif chart_view == "Budget Pace (Cumulative)":
                cum_df = build_cumulative_spending(df_expenses, sel_month)
                if cum_df.empty:
                    st.info(f"No daily expense records found for {sel_month}.")
                else:
                    fig_cum = go.Figure()
                    fig_cum.add_trace(
                        go.Scatter(
                            x=cum_df["Day"],
                            y=cum_df["Cumulative (RM)"],
                            mode="lines+markers",
                            name="Cumulative Spend",
                            line=dict(color=COLORS["expense"], width=3),
                            fill="tozeroy",
                            fillcolor="rgba(245, 158, 11, 0.16)",
                            hovertemplate="Day %{x}<br>Total Spent: RM %{y:,.2f}<extra></extra>",
                        )
                    )
                    fig_cum.add_hline(
                        y=current_budget_limit,
                        line_dash="dash",
                        line_color=COLORS["negative"],
                        annotation_text=f"Budget Limit: RM {current_budget_limit:,.0f}",
                        annotation_position="top left",
                        annotation_font=dict(color="#fca5a5", size=11),
                    )
                    y_top = max(float(cum_df["Cumulative (RM)"].max()), current_budget_limit) * 1.15
                    fig_cum.update_layout(
                        title=dict(text=f"Cumulative Spending vs Budget ({sel_month})", font=dict(color="#f8fafc", size=15)),
                        xaxis_title="Day of Month",
                        yaxis_title="RM",
                        paper_bgcolor="rgba(15, 23, 42, 0.82)",
                        plot_bgcolor="rgba(0, 0, 0, 0)",
                        font=dict(color="#f8fafc", size=12),
                        xaxis=dict(fixedrange=True, dtick=5, gridcolor="rgba(148, 163, 184, 0.15)"),
                        yaxis=dict(fixedrange=True, range=[0, y_top], gridcolor="rgba(148, 163, 184, 0.15)"),
                        margin=dict(t=50, b=35, l=15, r=15),
                        showlegend=False,
                        height=340,
                    )
                    st.plotly_chart(fig_cum, use_container_width=True, config=PLOTLY_CONFIG)

            elif chart_view == "Spending by Day of Week":
                wk_df = build_weekday_spending(df_expenses, sel_month)
                if wk_df.empty or float(wk_df["Amount (RM)"].sum()) <= 0:
                    st.info(f"No spending data by weekday for {sel_month}.")
                else:
                    max_day_val = float(wk_df["Amount (RM)"].max())
                    bar_colors = [
                        COLORS["negative"] if v == max_day_val and v > 0 else COLORS["income"]
                        for v in wk_df["Amount (RM)"]
                    ]
                    fig_wk = go.Figure(
                        go.Bar(
                            x=wk_df["Day"],
                            y=wk_df["Amount (RM)"],
                            marker_color=bar_colors,
                            text=wk_df["Amount (RM)"].apply(lambda v: f"RM {v:,.0f}" if v > 0 else ""),
                            textposition="outside",
                            textfont=dict(color="#f8fafc", size=11),
                            hovertemplate="%{x}: RM %{y:,.2f}<extra></extra>",
                        )
                    )
                    fig_wk.update_layout(
                        title=dict(text=f"Spending by Day of Week ({sel_month})", font=dict(color="#f8fafc", size=15)),
                        xaxis_title="",
                        yaxis_title="RM",
                        paper_bgcolor="rgba(15, 23, 42, 0.82)",
                        plot_bgcolor="rgba(0, 0, 0, 0)",
                        font=dict(color="#f8fafc", size=12),
                        xaxis=dict(fixedrange=True, gridcolor="rgba(148, 163, 184, 0.15)"),
                        yaxis=dict(fixedrange=True, range=[0, max(max_day_val * 1.22, 1.0)], gridcolor="rgba(148, 163, 184, 0.15)"),
                        margin=dict(t=50, b=30, l=15, r=15),
                        height=340,
                    )
                    st.plotly_chart(fig_wk, use_container_width=True, config=PLOTLY_CONFIG)
                    top_day = wk_df.loc[wk_df["Amount (RM)"].idxmax(), "Day"]
                    st.caption(f"Highest spending day in {sel_month}: **{top_day}** (RM {max_day_val:,.2f}).")

            elif chart_view == "This Month vs Last Month":
                mom_df, prev_month = build_mom_category_comparison(df_expenses, sel_month)
                if mom_df.empty:
                    st.info("Not enough data to compare with the previous month.")
                else:
                    fig_mom = go.Figure()
                    fig_mom.add_trace(
                        go.Bar(
                            y=mom_df["Category"],
                            x=mom_df["Previous (RM)"],
                            name=prev_month,
                            orientation="h",
                            marker_color="rgba(148, 163, 184, 0.65)",
                            hovertemplate="%{y} (" + prev_month + "): RM %{x:,.2f}<extra></extra>",
                        )
                    )
                    fig_mom.add_trace(
                        go.Bar(
                            y=mom_df["Category"],
                            x=mom_df["Current (RM)"],
                            name=sel_month,
                            orientation="h",
                            marker_color=COLORS["expense"],
                            hovertemplate="%{y} (" + sel_month + "): RM %{x:,.2f}<extra></extra>",
                        )
                    )
                    chart_h = max(320, len(mom_df) * 52 + 80)
                    fig_mom.update_layout(
                        barmode="group",
                        title=dict(text=f"Category Comparison: {sel_month} vs {prev_month}", font=dict(color="#f8fafc", size=15)),
                        xaxis_title="RM",
                        yaxis_title="",
                        paper_bgcolor="rgba(15, 23, 42, 0.82)",
                        plot_bgcolor="rgba(0, 0, 0, 0)",
                        font=dict(color="#f8fafc", size=12),
                        xaxis=dict(fixedrange=True, gridcolor="rgba(148, 163, 184, 0.15)"),
                        yaxis=dict(fixedrange=True),
                        margin=dict(t=55, b=30, l=10, r=15),
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                        height=chart_h,
                    )
                    st.plotly_chart(fig_mom, use_container_width=True, config=PLOTLY_CONFIG)

# --- TAB 4: GOALS ---
with tab_goals:
    st.markdown('<div class="section-banner">Savings Goals (Sinking Funds)</div>', unsafe_allow_html=True)
    if df_goals.empty:
        st.info("No savings goals set yet. Open the sidebar menu (>>) to create one.")
    else:
        for _, row in df_goals.iterrows():
            g_name = str(row.get("Goal Name", "Goal"))
            curr = float(pd.to_numeric(row.get("Current (RM)", 0), errors="coerce") or 0.0)
            target = max(float(pd.to_numeric(row.get("Target (RM)", 1), errors="coerce") or 1.0), 1.0)
            pct_goal = (curr / target) * 100.0
            badge = "ACHIEVED" if pct_goal >= 100 else f"{pct_goal:.1f}%"
            badge_color = COLORS["positive"] if pct_goal >= 100 else COLORS["income"]

            render_kpi_card(
                f"{g_name} ({badge})",
                f"RM {curr:,.2f} / RM {target:,.2f}",
                badge_color,
            )
            st.progress(min(curr / target, 1.0))

# --- TAB 5: PORTFOLIO ---
with tab_assets:
    st.markdown('<div class="section-banner">Assets & Liabilities</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        render_kpi_card("Total Savings", f"RM {summary['total_savings']:,.2f}", COLORS["positive"])
        alloc_df = build_savings_allocation(df_savings)
        if alloc_df.empty:
            st.info("No savings platforms added yet.")
        else:
            fig_sav = px.pie(
                alloc_df,
                values="Balance (RM)",
                names="Platform",
                hole=0.5,
                color_discrete_sequence=px.colors.qualitative.Prism,
            )
            fig_sav.update_traces(
                textposition="inside",
                textinfo="percent",
                hovertemplate="<b>%{label}</b><br>RM %{value:,.2f} (%{percent})<extra></extra>",
            )
            fig_sav.update_layout(
                title=dict(text="Savings Allocation", font=dict(color="#f8fafc", size=14)),
                paper_bgcolor="rgba(15, 23, 42, 0.82)",
                plot_bgcolor="rgba(0, 0, 0, 0)",
                font=dict(color="#f8fafc", size=12),
                margin=dict(t=40, b=15, l=10, r=10),
                legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
                height=300,
            )
            st.plotly_chart(fig_sav, use_container_width=True, config=PLOTLY_CONFIG)
            st.dataframe(
                alloc_df,
                hide_index=True,
                use_container_width=True,
                column_config={
                    "Platform": "Platform",
                    "Balance (RM)": st.column_config.NumberColumn("Balance (RM)", format="RM %.2f"),
                    "Share (%)": st.column_config.NumberColumn("Share (%)", format="%.1f%%"),
                },
            )
    with c2:
        render_kpi_card("Total Liabilities", f"RM {summary['total_debts']:,.2f}", COLORS["negative"])
        if df_debts.empty:
            st.info("No debts recorded.")
        else:
            st.dataframe(
                df_debts.rename(columns={"Debt Amount (RM)": "Balance (RM)"}),
                hide_index=True,
                use_container_width=True,
                column_config={
                    "Debt Name": "Debt Name",
                    "Balance (RM)": st.column_config.NumberColumn("Balance (RM)", format="RM %.2f"),
                },
            )
