import streamlit as st
import pandas as pd
import datetime
import time
import matplotlib.pyplot as plt
from streamlit_gsheets import GSheetsConnection

# Page Configuration
st.set_page_config(page_title="Money Manager", page_icon="💰", layout="wide")

# --- SECURITY PIN AUTHENTICATION ---
def check_password():
    SECRET_PIN = st.secrets.get("password")
    
    if not SECRET_PIN:
        st.error("🔑 Security Configuration Error: Please set the 'password' variable in your Streamlit Cloud Secrets.")
        st.stop()
        
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False

    if not st.session_state["authenticated"]:
        st.html("""
            <style>
            .login-container {
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                text-align: center;
                margin-top: 15vh;
            }
            .login-title {
                font-size: 32px !important;
                font-weight: 700 !important;
                color: #ffffff;
                margin-bottom: 16px !important;
            }
            .login-subtitle {
                font-size: 20px !important;
                font-weight: 500 !important;
                color: #e0e0e0 !important;
                margin-bottom: 15px !important;
            }
            </style>
        """)
        st.markdown("""
            <div class="login-container">
                <div class="login-title">💰 Money Manager</div>
                <div class="login-subtitle">🔒 Enter Security PIN</div>
            </div>
        """, unsafe_allow_html=True)
        
        pin_input = st.text_input("PIN", type="password", label_visibility="collapsed", placeholder="Enter your PIN")
        if st.button("Unlock App", use_container_width=True, type="primary"):
            if pin_input == str(SECRET_PIN):
                st.session_state["authenticated"] = True
                st.rerun()
            else:
                st.error("Invalid PIN! Access denied.")
        st.stop()

# Run password check immediately
check_password()

# --- BULLETPROOF CSS INJECTION (Centers tabs & sets tab font to 18px with borders) ---
st.html("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;700&display=swap');
    
    html, body, [class*='css'], .stMarkdown, p, div {
        font-family: 'Roboto', sans-serif !important;
    }
    
    header[data-testid='stHeader'],
    .stAppHeader,
    [data-testid='stToolbar'],
    [data-testid='stDecoration'],
    [data-testid='stStatusWidget'] {
        display: none !important;
        height: 0px !important;
        visibility: hidden !important;
    }
    
    .stApp, [data-testid='stAppViewContainer'], section.main {
        padding-top: 0px !important;
        margin-top: 0px !important;
    }
    
    [data-testid='stAppViewBlockContainer'],
    [data-testid='stMainBlockContainer'],
    .stMainBlockContainer,
    .main .block-container,
    .block-container {
        padding-top: 0.4rem !important;
        margin-top: -15px !important;
        padding-bottom: 90px !important;
        padding-left: 0.8rem !important;
        padding-right: 0.8rem !important;
        max-width: 100% !important;
    }
    
    .header-title {
        text-align: center !important;
        font-size: 26px !important;
        font-weight: 700 !important;
        color: #ffffff;
        margin-top: 0px !important;
        padding-top: 4px !important;
        margin-bottom: 10px !important;
        letter-spacing: 0.5px;
        display: block !important;
    }
    
    .metric-container {
        background: linear-gradient(145deg, #1a1a1a, #242424);
        border-radius: 10px;
        padding: 9px 12px;
        margin-bottom: 6px;
        border: 1px solid #363636;
        box-shadow: 0 2px 5px rgba(0,0,0,0.35);
    }
    .metric-label {
        font-size: 9.5px !important;
        color: #a8a8a8;
        text-transform: uppercase;
        font-weight: 500;
        letter-spacing: 0.5px;
    }
    .metric-value {
        font-size: 14px !important;
        font-weight: 700;
        color: #ffffff;
        margin-top: 2px;
    }

    /* 1. KONTENA TAB NAVIGASI DI TENGAH SKRIN */
    div[data-testid='stTabs'] {
        width: 100% !important;
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
    }

    div[data-testid='stTabs'] > div[role='tablist'] {
        display: flex !important;
        justify-content: center !important;
        align-items: center !important;
        width: 100% !important;
        gap: 5px !important;
        background-color: #141414 !important;
        padding: 6px !important;
        border-radius: 12px !important;
        border: 1px solid #2e2e2e !important;
        margin: 0 auto 10px auto !important;
        overflow-x: hidden !important;
    }
    
    /* 2. GAYA BULLETPROOF UNTUK BUTANG TAB STREAMLIT BASEWEB */
    div[data-testid='stTabs'] button[data-baseweb='tab'],
    div[data-testid='stTabs'] button[role='tab'] {
        flex: 1 1 0px !important;
        min-width: 0 !important;
        height: 50px !important;
        padding: 2px 1px !important;
        margin: 0 !important;
        border-radius: 8px !important;
        border: 1px solid #333333 !important;
        background-color: #1f1f1f !important;
        color: #9e9e9e !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
    }
    
    /* Menyasar teks di dalam butang tab Streamlit dengan saiz 18px */
    div[data-testid='stTabs'] button[data-baseweb='tab'] p,
    div[data-testid='stTabs'] button[role='tab'] p,
    div[data-testid='stTabs'] button[data-baseweb='tab'] span,
    div[data-testid='stTabs'] button[role='tab'] span {
        font-size: 18px !important; /* Diperbesarkan kepada 18px */
        font-weight: 700 !important;
        margin: 0 auto !important;
        text-align: center !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
        line-height: 1 !important;
    }
    
    /* GAYA TAB AKTIF (SELESTED TAB) */
    div[data-testid='stTabs'] button[data-baseweb='tab'][aria-selected='true'],
    div[data-testid='stTabs'] button[role='tab'][aria-selected='true'] {
        background-color: #1a365d !important;
        border: 1px solid #4da6ff !important;
        color: #ffffff !important;
        box-shadow: 0 2px 6px rgba(77, 166, 255, 0.25) !important;
    }
    
    div[data-testid='stTabs'] button[data-baseweb='tab'][aria-selected='true'] p,
    div[data-testid='stTabs'] button[role='tab'][aria-selected='true'] p {
        font-weight: 700 !important;
        color: #ffffff !important;
    }
    
    div[data-testid='stTabs'] div[data-baseweb='tab-highlight'] {
        display: none !important;
    }
    
    div[data-testid='stTabs'] div[data-baseweb='tab-panel'] {
        width: 100% !important;
    }
    </style>
""")

# --- GOOGLE SHEETS CONNECTION ---
conn = st.connection("gsheets", type=GSheetsConnection)

# English Category Icons & Mapping (Compatible with legacy Malay records)
CATEGORY_ICONS = {
    "Food & Dining": "🍔 Food & Dining",
    "Makanan & Minuman": "🍔 Food & Dining",
    "Rent & Loans": "🏠 Rent & Loans",
    "Ansuran & Sewa": "🏠 Rent & Loans",
    "Utilities & Bills": "💡 Utilities & Bills",
    "Utiliti & Bil": "💡 Utilities & Bills",
    "Transportation": "🚗 Transportation",
    "Pengangkutan": "🚗 Transportation",
    "Entertainment": "🎬 Entertainment",
    "Hiburan": "🎬 Entertainment",
    "Healthcare": "💊 Healthcare",
    "Kesihatan": "💊 Healthcare",
    "Shopping": "🛍️ Shopping",
    "Beli-belah": "🛍️ Shopping",
    "Others": "📦 Others",
    "Lain-lain": "📦 Others"
}

EXPENSE_CATEGORIES = [
    "🍔 Food & Dining",
    "🏠 Rent & Loans",
    "💡 Utilities & Bills",
    "🚗 Transportation",
    "🎬 Entertainment",
    "💊 Healthcare",
    "🛍️ Shopping",
    "📦 Others"
]

INCOME_CATEGORIES = [
    "💵 Income: Salary",
    "💵 Income: Side Hustle",
    "💵 Income: Bonus / Dividend",
    "💵 Income: Others"
]

def format_category_icon(cat):
    cat_str = str(cat)
    if cat_str.startswith("💵 Pendapatan:"):
        return cat_str.replace("💵 Pendapatan:", "💵 Income:")
    for k, v in CATEGORY_ICONS.items():
        if k in cat_str:
            return v
    return cat_str

@st.cache_data(ttl=60)
def load_data(worksheet_name, columns):
    for _ in range(3):
        try:
            df = conn.read(worksheet=worksheet_name, ttl="60s")
            if df.empty or len(df.columns) == 0:
                return pd.DataFrame(columns=columns)
            df = df.dropna(how="all")
            for col in columns:
                if col not in df.columns:
                    df[col] = None
            return df[columns]
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                time.sleep(2)
                continue
            return pd.DataFrame(columns=columns)
    return pd.DataFrame(columns=columns)

def save_data(df, worksheet_name):
    try:
        conn.update(worksheet=worksheet_name, data=df)
        st.cache_data.clear()
        return True
    except Exception as e:
        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
            st.error("⚠️ Server busy (rate limit). Please wait 30 seconds and try again.")
        else:
            st.error(f"Error saving data: {e}")
        return False

# Load all data from Google Sheets
df_all_records = load_data("Perbelanjaan", ["Tarikh", "Kategori", "Jumlah (RM)", "Nota"])
df_savings = load_data("Simpanan", ["Platform", "Jumlah Simpanan (RM)"])
df_debts = load_data("Hutang", ["Nama Hutang", "Jumlah Hutang (RM)"])
df_goals = load_data("Matlamat", ["Nama Matlamat", "Sasaran (RM)", "Semasa (RM)"])
df_budget = load_data("Bajet", ["Had Bajet (RM)"])

current_budget_limit = 1500.00
if not df_budget.empty and "Had Bajet (RM)" in df_budget.columns:
    try:
        current_budget_limit = float(df_budget.iloc[0]["Had Bajet (RM)"])
    except Exception:
        current_budget_limit = 1500.00

if not df_all_records.empty:
    df_all_records["Cat_Str"] = df_all_records["Kategori"].astype(str)
    mask_income = df_all_records["Cat_Str"].str.startswith(("💵 Pendapatan", "💵 Income"))
    df_income = df_all_records[mask_income].drop(columns=["Cat_Str"]).copy()
    df_expenses = df_all_records[~mask_income].drop(columns=["Cat_Str"]).copy()
    df_all_records = df_all_records.drop(columns=["Cat_Str"])
else:
    df_income = pd.DataFrame(columns=["Tarikh", "Kategori", "Jumlah (RM)", "Nota"])
    df_expenses = pd.DataFrame(columns=["Tarikh", "Kategori", "Jumlah (RM)", "Nota"])

# --- NEW TRANSACTION MODAL ---
@st.dialog("➕ New Transaction")
def quick_add_modal():
    q_type = st.radio("Transaction Type", ["Expense", "Income"], horizontal=True)
    q_col1, q_col2 = st.columns(2)
    q_date = q_col1.date_input("Date", datetime.date.today())
    q_amt = q_col2.number_input("Amount (RM)", min_value=0.01, step=1.0, format="%.2f")
    
    if q_type == "Expense":
        q_cat = st.selectbox("Category", EXPENSE_CATEGORIES)
    else:
        q_cat = st.selectbox("Source", INCOME_CATEGORIES)
        
    q_note = st.text_input("Note / Description", placeholder="e.g., Lunch, Groceries, Grab")
    
    if st.button("💾 Save Transaction", use_container_width=True, type="primary"):
        new_row = pd.DataFrame([{"Tarikh": str(q_date), "Kategori": q_cat, "Jumlah (RM)": q_amt, "Nota": q_note}])
        updated_records = pd.concat([df_all_records, new_row], ignore_index=True)
        if save_data(updated_records, "Perbelanjaan"):
            st.success("Transaction saved!")
            time.sleep(0.8)
            st.rerun()

# --- DISPLAY TOP HEADER ---
st.markdown("<div class='header-title'>💰 Money Manager</div>", unsafe_allow_html=True)

# --- CALCULATE METRICS ---
total_savings = pd.to_numeric(df_savings["Jumlah Simpanan (RM)"], errors="coerce").fillna(0).sum() if not df_savings.empty else 0.0
total_debts = pd.to_numeric(df_debts["Jumlah Hutang (RM)"], errors="coerce").fillna(0).sum() if not df_debts.empty else 0.0
net_worth = total_savings - total_debts

current_month = datetime.date.today().strftime("%Y-%m")
monthly_expenses = 0.0
monthly_income = 0.0

if not df_expenses.empty:
    df_exp_temp = df_expenses.copy()
    df_exp_temp["Jumlah (RM)"] = pd.to_numeric(df_exp_temp["Jumlah (RM)"], errors="coerce").fillna(0)
    df_exp_temp["Month"] = pd.to_datetime(df_exp_temp["Tarikh"], errors="coerce").dt.to_period("M").astype(str)
    monthly_expenses = df_exp_temp[df_exp_temp["Month"] == current_month]["Jumlah (RM)"].sum()

if not df_income.empty:
    df_inc_temp = df_income.copy()
    df_inc_temp["Jumlah (RM)"] = pd.to_numeric(df_inc_temp["Jumlah (RM)"], errors="coerce").fillna(0)
    df_inc_temp["Month"] = pd.to_datetime(df_inc_temp["Tarikh"], errors="coerce").dt.to_period("M").astype(str)
    monthly_income = df_inc_temp[df_inc_temp["Month"] == current_month]["Jumlah (RM)"].sum()

net_cashflow = monthly_income - monthly_expenses

# --- SIDEBAR ---
st.sidebar.header("⚙️ Management")
menu = st.sidebar.selectbox("Select Action", [
    "Add Expense", 
    "Add Income", 
    "Manage Savings", 
    "Manage Debts", 
    "Manage Goals", 
    "Set Monthly Budget"
])

if menu == "Add Expense":
    exp_date = st.sidebar.date_input("Date", datetime.date.today())
    exp_cat = st.sidebar.selectbox("Category", EXPENSE_CATEGORIES)
    exp_amt = st.sidebar.number_input("Amount (RM)", min_value=0.01, step=1.0, format="%.2f")
    exp_note = st.sidebar.text_input("Description / Note", placeholder="e.g., Lunch")
    
    if st.sidebar.button("💾 Save Expense", use_container_width=True):
        new_row = pd.DataFrame([{"Tarikh": str(exp_date), "Kategori": exp_cat, "Jumlah (RM)": exp_amt, "Nota": exp_note}])
        df_all_records = pd.concat([df_all_records, new_row], ignore_index=True)
        if save_data(df_all_records, "Perbelanjaan"):
            st.sidebar.success("Expense saved!")
            time.sleep(1)
            st.rerun()

elif menu == "Add Income":
    inc_date = st.sidebar.date_input("Date", datetime.date.today())
    inc_source = st.sidebar.selectbox("Income Source", INCOME_CATEGORIES)
    inc_amt = st.sidebar.number_input("Amount (RM)", min_value=0.01, step=10.0, format="%.2f")
    inc_note = st.sidebar.text_input("Note", placeholder="e.g., Monthly Salary")
    
    if st.sidebar.button("💾 Save Income", use_container_width=True):
        new_row = pd.DataFrame([{"Tarikh": str(inc_date), "Kategori": inc_source, "Jumlah (RM)": inc_amt, "Nota": inc_note}])
        df_all_records = pd.concat([df_all_records, new_row], ignore_index=True)
        if save_data(df_all_records, "Perbelanjaan"):
            st.sidebar.success("Income recorded!")
            time.sleep(1)
            st.rerun()

elif menu == "Manage Savings":
    platform_list = ["+ Add New Platform"] + (df_savings["Platform"].dropna().unique().tolist() if not df_savings.empty else [])
    sel_p = st.sidebar.selectbox("Select Platform", platform_list)
    
    if sel_p == "+ Add New Platform":
        platform = st.sidebar.text_input("New Platform Name", placeholder="e.g., ASB").strip()
        init_val = 0.0
    else:
        platform = sel_p
        init_val = float(pd.to_numeric(df_savings.loc[df_savings["Platform"] == platform, "Jumlah Simpanan (RM)"].values[0], errors="coerce") or 0.0)
        
    sav_amt = st.sidebar.number_input("Current Balance (RM)", min_value=0.0, value=init_val, step=10.0, format="%.2f")
    st.sidebar.caption("Tip: Set to 0.00 to remove this platform.")
    
    if st.sidebar.button("💾 Update Savings", use_container_width=True):
        if platform:
            if not df_savings.empty and platform in df_savings["Platform"].values:
                df_savings.loc[df_savings["Platform"] == platform, "Jumlah Simpanan (RM)"] = sav_amt
            else:
                df_savings = pd.concat([df_savings, pd.DataFrame([{"Platform": platform, "Jumlah Simpanan (RM)": sav_amt}])], ignore_index=True)
            df_savings = df_savings[pd.to_numeric(df_savings["Jumlah Simpanan (RM)"], errors="coerce").fillna(0) > 0]
            if save_data(df_savings, "Simpanan"):
                st.sidebar.success("Savings updated!")
                time.sleep(1)
                st.rerun()

elif menu == "Manage Debts":
    debt_list = ["+ Add New Debt"] + (df_debts["Nama Hutang"].dropna().unique().tolist() if not df_debts.empty else [])
    sel_d = st.sidebar.selectbox("Select Debt", debt_list)
    
    if sel_d == "+ Add New Debt":
        debt_name = st.sidebar.text_input("New Debt Name", placeholder="e.g., Car Loan").strip()
        init_debt = 0.0
    else:
        debt_name = sel_d
        init_debt = float(pd.to_numeric(df_debts.loc[df_debts["Nama Hutang"] == debt_name, "Jumlah Hutang (RM)"].values[0], errors="coerce") or 0.0)
        
    debt_amt = st.sidebar.number_input("Remaining Balance (RM)", min_value=0.0, value=init_debt, step=10.0, format="%.2f")
    st.sidebar.caption("Tip: Set to 0.00 once fully paid off.")
    
    if st.sidebar.button("💾 Update Debt", use_container_width=True):
        if debt_name:
            if not df_debts.empty and debt_name in df_debts["Nama Hutang"].values:
                df_debts.loc[df_debts["Nama Hutang"] == debt_name, "Jumlah Hutang (RM)"] = debt_amt
            else:
                df_debts = pd.concat([df_debts, pd.DataFrame([{"Nama Hutang": debt_name, "Jumlah Hutang (RM)": debt_amt}])], ignore_index=True)
            df_debts = df_debts[pd.to_numeric(df_debts["Jumlah Hutang (RM)"], errors="coerce").fillna(0) > 0]
            if save_data(df_debts, "Hutang"):
                st.sidebar.success("Debt updated!")
                time.sleep(1)
                st.rerun()

elif menu == "Manage Goals":
    goal_list = ["+ Add New Goal"] + (df_goals["Nama Matlamat"].dropna().unique().tolist() if not df_goals.empty else [])
    sel_g = st.sidebar.selectbox("Select Goal", goal_list)
    
    if sel_g == "+ Add New Goal":
        goal_name = st.sidebar.text_input("New Goal Name", placeholder="e.g., Emergency Fund").strip()
        init_target, init_curr = 1000.0, 0.0
    else:
        goal_name = sel_g
        row_g = df_goals.loc[df_goals["Nama Matlamat"] == goal_name].iloc[0]
        init_target = float(pd.to_numeric(row_g.get("Sasaran (RM)", 1000.0), errors="coerce") or 1000.0)
        init_curr = float(pd.to_numeric(row_g.get("Semasa (RM)", 0.0), errors="coerce") or 0.0)
        
    target_amt = st.sidebar.number_input("Target Amount (RM)", min_value=1.0, value=init_target, step=50.0, format="%.2f")
    curr_amt = st.sidebar.number_input("Saved So Far (RM)", min_value=0.0, value=init_curr, step=10.0, format="%.2f")
    
    if st.sidebar.button("💾 Save Goal", use_container_width=True):
        if goal_name:
            if not df_goals.empty and goal_name in df_goals["Nama Matlamat"].values:
                df_goals.loc[df_goals["Nama Matlamat"] == goal_name, ["Sasaran (RM)", "Semasa (RM)"]] = [target_amt, curr_amt]
            else:
                df_goals = pd.concat([df_goals, pd.DataFrame([{"Nama Matlamat": goal_name, "Sasaran (RM)": target_amt, "Semasa (RM)": curr_amt}])], ignore_index=True)
            if save_data(df_goals, "Matlamat"):
                st.sidebar.success("Goal updated!")
                time.sleep(1)
                st.rerun()
            
    if sel_g != "+ Add New Goal":
        if st.sidebar.button("🗑️ Delete Goal", type="primary", use_container_width=True):
            df_goals = df_goals[df_goals["Nama Matlamat"] != goal_name]
            if save_data(df_goals, "Matlamat"):
                st.sidebar.success("Goal deleted!")
                time.sleep(1)
                st.rerun()

elif menu == "Set Monthly Budget":
    new_budget = st.sidebar.number_input("Monthly Limit (RM)", min_value=10.0, value=current_budget_limit, step=50.0)
    if st.sidebar.button("💾 Save Budget", use_container_width=True):
        if save_data(pd.DataFrame([{"Had Bajet (RM)": new_budget}]), "Bajet"):
            st.sidebar.success("Budget updated!")
            time.sleep(1)
            st.rerun()

# --- TABS ---
tab_home, tab_tx, tab_analytics, tab_goals, tab_assets = st.tabs([
    "Home", 
    "History", 
    "Analytics", 
    "Goals", 
    "Portfolio"
])

# 1. HOME TAB
with tab_home:
    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown(f"<div class='metric-container'><div class='metric-label'>🏦 Total Savings</div><div class='metric-value'>RM {total_savings:,.2f}</div></div>", unsafe_allow_html=True)
    with col_right:
        st.markdown(f"<div class='metric-container'><div class='metric-label'>📉 Total Debt</div><div class='metric-value'>RM {total_debts:,.2f}</div></div>", unsafe_allow_html=True)

    with col_left:
        color_nw = "#23c14a" if net_worth >= 0 else "#ff4b4b"
        st.markdown(f"<div class='metric-container'><div class='metric-label'>⚖️ Net Worth</div><div class='metric-value' style='color: {color_nw};'>RM {net_worth:,.2f}</div></div>", unsafe_allow_html=True)
    with col_right:
        st.markdown(f"<div class='metric-container'><div class='metric-label'>💵 Income ({current_month})</div><div class='metric-value' style='color: #4da6ff;'>RM {monthly_income:,.2f}</div></div>", unsafe_allow_html=True)

    with col_left:
        st.markdown(f"<div class='metric-container'><div class='metric-label'>💸 Expenses ({current_month})</div><div class='metric-value' style='color: #ffa64d;'>RM {monthly_expenses:,.2f}</div></div>", unsafe_allow_html=True)
    with col_right:
        color_cf = "#23c14a" if net_cashflow >= 0 else "#ff4b4b"
        st.markdown(f"<div class='metric-container'><div class='metric-label'>📊 Net Cashflow</div><div class='metric-value' style='color: {color_cf};'>RM {net_cashflow:,.2f}</div></div>", unsafe_allow_html=True)

    budget_pct = (monthly_expenses / current_budget_limit) * 100 if current_budget_limit > 0 else 0
    rem_budget = current_budget_limit - monthly_expenses

    if budget_pct >= 100:
        st.error(f"🚨 Over Budget: {budget_pct:.1f}% (Exceeded by RM {abs(rem_budget):,.2f})")
    elif budget_pct >= 80:
        st.warning(f"⚠️ Near Limit: {budget_pct:.1f}% (Remaining: RM {rem_budget:,.2f})")
    else:
        st.success(f"✅ Budget Safe: {budget_pct:.1f}% (Remaining: RM {rem_budget:,.2f})")
    st.progress(min(budget_pct / 100.0, 1.0))

    if st.button("➕ New Transaction", use_container_width=True, type="primary"):
        quick_add_modal()

# 2. HISTORY TAB
with tab_tx:
    st.subheader("📝 Transaction History")
    if not df_all_records.empty:
        df_all_records["Kategori"] = df_all_records["Kategori"].apply(format_category_icon)
    
    edited_records = st.data_editor(
        df_all_records, 
        num_rows="dynamic", 
        use_container_width=True, 
        hide_index=True,
        column_config={
            "Tarikh": "Date",
            "Kategori": "Category",
            "Jumlah (RM)": st.column_config.NumberColumn("Amount (RM)", format="RM %.2f"),
            "Nota": "Note"
        },
        key="editor_transactions"
    )
    if st.button("💾 Save Changes", use_container_width=True):
        if save_data(edited_records.dropna(how="all"), "Perbelanjaan"):
            st.success("Records updated successfully!")
            time.sleep(1)
            st.rerun()

# 3. ANALYTICS TAB
with tab_analytics:
    if not df_expenses.empty and "Tarikh" in df_expenses.columns:
        df_exp_an = df_expenses.copy()
        df_exp_an["Kategori"] = df_exp_an["Kategori"].apply(format_category_icon)
        df_exp_an["Jumlah (RM)"] = pd.to_numeric(df_exp_an["Jumlah (RM)"], errors="coerce").fillna(0)
        df_exp_an["Month"] = pd.to_datetime(df_exp_an["Tarikh"], errors="coerce").dt.to_period("M").astype(str)
        month_list = sorted(df_exp_an["Month"].dropna().unique(), reverse=True)
        
        if len(month_list) > 0:
            sel_month = st.selectbox("Select Month", month_list, label_visibility="collapsed")
            df_filtered = df_exp_an[df_exp_an["Month"] == sel_month]
            total_sel_month = df_filtered["Jumlah (RM)"].sum()
            
            st.markdown(f"<p style='margin-bottom:8px; font-size:14px; font-weight:700; text-align:center;'>Total Expenses ({sel_month}): RM {total_sel_month:,.2f}</p>", unsafe_allow_html=True)
            
            sub_tab_category, sub_tab_trend = st.tabs(["📊 Category Breakdown", "📈 Monthly Trend"])
            
            with sub_tab_category:
                cat_sum = df_filtered.groupby("Kategori")["Jumlah (RM)"].sum().reset_index().sort_values(by="Jumlah (RM)", ascending=False)
                c_chart, c_table = st.columns([1.1, 1])
                with c_chart:
                    if not cat_sum.empty and cat_sum["Jumlah (RM)"].sum() > 0:
                        fig, ax = plt.subplots(figsize=(4.0, 3.0))
                        clean_labels = [k.split(" ", 1)[-1] if " " in k else k for k in cat_sum["Kategori"]]
                        ax.pie(cat_sum["Jumlah (RM)"], labels=clean_labels, autopct="%1.0f%%", startangle=140, colors=plt.cm.Set3.colors, textprops={'fontsize': 8})
                        ax.axis("equal")
                        plt.tight_layout()
                        st.pyplot(fig)
                with c_table:
                    st.dataframe(
                        cat_sum.rename(columns={"Kategori": "Category", "Jumlah (RM)": "Amount (RM)"}), 
                        hide_index=True, 
                        use_container_width=True
                    )
            
            with sub_tab_trend:
                st.markdown("<p style='margin:0 0 6px 0; font-size:13px; font-weight:700; text-align:center;'>Monthly Spending Pattern</p>", unsafe_allow_html=True)
                monthly_trend = df_exp_an.groupby("Month")["Jumlah (RM)"].sum().reset_index().sort_values(by="Month")
                fig2, ax2 = plt.subplots(figsize=(6.5, 2.5))
                ax2.plot(monthly_trend["Month"], monthly_trend["Jumlah (RM)"], marker="o", color="#4da6ff", linewidth=2)
                ax2.fill_between(monthly_trend["Month"], monthly_trend["Jumlah (RM)"], color="#4da6ff", alpha=0.1)
                ax2.set_ylabel("RM", fontsize=8)
                ax2.tick_params(axis='both', which='major', labelsize=8)
                ax2.grid(True, linestyle="--", alpha=0.4)
                plt.tight_layout()
                st.pyplot(fig2)
        else:
            st.info("No valid date records available.")
    else:
        st.info("No expense data yet. Add your first expense to view analytics.")

# 4. GOALS TAB
with tab_goals:
    st.subheader("🎯 Savings Goals (Sinking Funds)")
    if not df_goals.empty:
        for _, row in df_goals.iterrows():
            g_name = row.get("Nama Matlamat", "Goal")
            curr = float(pd.to_numeric(row.get("Semasa (RM)", 0), errors="coerce") or 0.0)
            target = float(pd.to_numeric(row.get("Sasaran (RM)", 1), errors="coerce") or 1.0)
            target = max(target, 1.0)
            pct = (curr / target) * 100
            
            status_badge = "🎉 ACHIEVED!" if pct >= 100 else f"({pct:.1f}%)"
            st.write(f"**{g_name}**: RM {curr:,.2f} / RM {target:,.2f} **{status_badge}**")
            st.progress(min(curr / target, 1.0))
    else:
        st.info("No savings goals set yet. Open the sidebar menu to create one.")

# 5. PORTFOLIO TAB
with tab_assets:
    st.subheader("🏦 Assets & Liabilities")
    c1, c2 = st.columns(2)
    with c1:
        st.write("**💰 Savings by Platform**")
        st.dataframe(
            df_savings.rename(columns={"Platform": "Platform", "Jumlah Simpanan (RM)": "Balance (RM)"}), 
            hide_index=True, 
            use_container_width=True
        )
    with c2:
        st.write("**📉 Liabilities / Debts**")
        st.dataframe(
            df_debts.rename(columns={"Nama Hutang": "Debt Name", "Jumlah Hutang (RM)": "Balance (RM)"}), 
            hide_index=True, 
            use_container_width=True
        )
