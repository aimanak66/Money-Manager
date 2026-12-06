import streamlit as st
import pandas as pd
import datetime
import time
import base64
import re
from io import BytesIO
import requests
import matplotlib.pyplot as plt
from streamlit_gsheets import GSheetsConnection

try:
    from PIL import Image, ImageOps
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# Page Configuration
st.set_page_config(page_title="Money Manager", page_icon="💰", layout="wide")

# Base Custom CSS
def inject_css():
    css_code = """
        <style>
        [data-testid='stDecoration'], [data-testid='stStatusWidget'] { 
            display: none !important; 
            height: 0px !important; 
            visibility: hidden !important; 
        }
        [data-testid='stToolbarActions'], [data-testid='stMainMenu'], [data-testid='stAppDeployButton'] {
            display: none !important;
        }
        header[data-testid='stHeader'], .stAppHeader {
            background-color: transparent !important;
        }

        /* Butang >> (Sidebar Toggle) supaya sentiasa menonjol atas apa-apa background */
        [data-testid='stExpandSidebarButton'] button,
        [data-testid='collapsedControl'] button,
        [data-testid='stSidebarCollapsedControl'] button {
            background-color: rgba(15, 15, 15, 0.85) !important;
            color: #ffffff !important;
            border: 1px solid rgba(255, 255, 255, 0.25) !important;
            border-radius: 10px !important;
            backdrop-filter: blur(8px);
            -webkit-backdrop-filter: blur(8px);
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.45) !important;
        }
        [data-testid='stExpandSidebarButton'] svg,
        [data-testid='collapsedControl'] svg,
        [data-testid='stSidebarCollapsedControl'] svg {
            fill: #ffffff !important;
            color: #ffffff !important;
        }

        .stApp, [data-testid='stAppViewContainer'], section.main { 
            padding-top: 0px !important; 
            margin-top: 0px !important; 
        }
        [data-testid='stAppViewBlockContainer'], [data-testid='stMainBlockContainer'], .stMainBlockContainer, .main .block-container, .block-container { 
            padding-top: 2.5rem !important;
            padding-bottom: 40px !important; 
            padding-left: 0.8rem !important; 
            padding-right: 0.8rem !important; 
            max-width: 100% !important; 
        }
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

        /* Tajuk utama dengan latar gelap berkaca supaya jelas di semua background */
        .header-title-wrap {
            display: flex;
            justify-content: center;
            margin-top: 0px !important;
            margin-bottom: 12px !important;
        }
        .header-title { 
            text-align: center !important; 
            font-size: 24px !important; 
            font-weight: 700 !important; 
            color: #ffffff !important; 
            letter-spacing: 0.5px; 
            background: rgba(15, 15, 15, 0.82);
            backdrop-filter: blur(10px);
            -webkit-backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 12px;
            padding: 6px 20px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.45);
            display: inline-block !important; 
        }

        .metric-container { 
            background: rgba(20, 20, 20, 0.85); 
            backdrop-filter: blur(8px);
            -webkit-backdrop-filter: blur(8px);
            border-radius: 10px; 
            padding: 9px 12px; 
            margin-bottom: 6px; 
            border: 1px solid rgba(255, 255, 255, 0.16); 
            box-shadow: 0 2px 8px rgba(0,0,0,0.4); 
        }
        .metric-label { 
            font-size: 9.5px !important; 
            color: #c8c8c8; 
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

               /* Bar latar gelap berkaca untuk 5 tab navigasi */
        div[data-testid='stTabs'] div[role="tablist"] {
            display: flex !important;
            justify-content: space-between !important;
            align-items: center !important;
            width: 100% !important;
            background: rgba(15, 15, 15, 0.85) !important;
            backdrop-filter: blur(10px);
            -webkit-backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.18) !important;
            border-radius: 12px !important;
            padding: 6px !important;
            gap: 6px !important;
            margin-bottom: 12px !important;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.45) !important;
        }

        /* Setiap butang tab: lebar sekata + border halus yang kemas */
        div[data-testid='stTabs'] button[data-baseweb="tab"] {
            flex: 1 1 0 !important;
            justify-content: center !important;
            align-items: center !important;
            height: 40px !important;
            padding: 4px 4px !important;
            margin: 0 !important;
            border-radius: 8px !important;
            background-color: rgba(255, 255, 255, 0.05) !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            transition: all 0.2s ease !important;
        }

        /* Teks di dalam setiap tab (saiz optimum untuk skrin telefon) */
        div[data-testid='stTabs'] button[data-baseweb="tab"] p,
        div[data-testid='stTabs'] button[data-baseweb="tab"] * {
            font-size: 13px !important;
            font-weight: 700 !important;
            color: #e2e2e2 !important;
            white-space: nowrap !important;
        }

        /* Gaya tab yang sedang aktif (dipilih) */
        div[data-testid='stTabs'] button[data-baseweb="tab"][aria-selected="true"] {
            background: linear-gradient(135deg, #ff4b4b, #d93838) !important;
            border: 1px solid #ff7575 !important;
            box-shadow: 0 2px 8px rgba(255, 75, 75, 0.45) !important;
        }

        div[data-testid='stTabs'] button[data-baseweb="tab"][aria-selected="true"] p,
        div[data-testid='stTabs'] button[data-baseweb="tab"][aria-selected="true"] * {
            color: #ffffff !important;
        }

        /* Buang garisan bawah lalai Streamlit supaya nampak bersih */
        div[data-testid='stTabs'] div[data-baseweb='tab-highlight'],
        div[data-testid='stTabs'] div[data-baseweb='tab-border'] { 
            display: none !important; 
        }
        div[data-testid='stTabs'] div[data-baseweb='tab-panel'] { 
            width: 100% !important; 
        }
        </style>
    """
    st.markdown(css_code, unsafe_allow_html=True)

inject_css()

def prepare_background_image(uploaded_file, max_dim=1600, quality=80):
    raw_bytes = uploaded_file.getvalue()
    mime_type = uploaded_file.type or "image/jpeg"
    if not PIL_AVAILABLE:
        st.sidebar.warning("⚠️ 'Pillow' is missing in requirements.txt. Large photos may fail to load.")
        return raw_bytes, mime_type
    try:
        img = Image.open(BytesIO(raw_bytes))
        img = ImageOps.exif_transpose(img).convert("RGB")
        img.thumbnail((max_dim, max_dim), Image.LANCZOS)
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        return buf.getvalue(), "image/jpeg"
    except Exception as e:
        st.sidebar.error(f"Could not process image: {e}")
        return None, None

@st.cache_data(ttl=3600)
def fetch_image_as_data_uri(url):
    if not url:
        return ""
    if "drive.google.com" in url:
        match = re.search(r"/d/([a-zA-Z0-9_-]+)", url)
        if not match:
            return ""
        file_id = match.group(1)
        direct_url = f"https://drive.google.com/uc?export=download&id={file_id}"
        try:
            resp = requests.get(direct_url, timeout=15)
            content_type = resp.headers.get("Content-Type", "")
            if resp.status_code == 200 and "image" in content_type:
                b64 = base64.b64encode(resp.content).decode("utf-8")
                return f"data:{content_type};base64,{b64}"
        except Exception:
            return ""
        return ""
    return url

def apply_custom_background(bg_source, overlay_alpha=0.65):
    if not bg_source:
        return
    alpha = max(0.0, min(0.95, float(overlay_alpha)))
    bg_css = f"""
        <style>
        .stApp {{
            background-image: linear-gradient(rgba(0, 0, 0, {alpha}), rgba(0, 0, 0, {alpha})), url("{bg_source}");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
            background-repeat: no-repeat;
        }}
        [data-testid="stAppViewContainer"], section.main {{
            background: transparent !important;
        }}
        </style>
    """
    st.markdown(bg_css, unsafe_allow_html=True)

def check_password():
    SECRET_PIN = st.secrets.get("password")
    
    if not SECRET_PIN:
        st.error("🔑 Security Configuration Error: Please set the 'password' variable in your Streamlit Cloud Secrets.")
        st.stop()
        
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False

    if not st.session_state["authenticated"]:
        st.markdown("<div class='login-container'><div class='login-title'>💰 Money Manager</div><div class='login-subtitle'>🔒 Enter Security PIN</div></div>", unsafe_allow_html=True)
        pin_input = st.text_input("PIN", type="password", label_visibility="collapsed", placeholder="Enter your PIN")
        if st.button("Unlock App", use_container_width=True, type="primary"):
            if pin_input == str(SECRET_PIN):
                st.session_state["authenticated"] = True
                st.rerun()
            else:
                st.error("Invalid PIN! Access denied.")
        st.stop()

check_password()

conn = st.connection("gsheets", type=GSheetsConnection)

CATEGORY_ICONS = {
    "Food & Dining": "🍔 Food & Dining",
    "Rent & Loans": "🏠 Rent & Loans",
    "Utilities & Bills": "💡 Utilities & Bills",
    "Transportation": "🚗 Transportation",
    "Entertainment": "🎬 Entertainment",
    "Healthcare": "💊 Healthcare",
    "Shopping": "🛍️ Shopping",
    "Others": "📦 Others"
}

EXPENSE_CATEGORIES = list(CATEGORY_ICONS.values())

INCOME_CATEGORIES = [
    "💵 Income: Salary",
    "💵 Income: Side Hustle",
    "💵 Income: Bonus / Dividend",
    "💵 Income: Others"
]

def format_category_icon(cat):
    cat_str = str(cat)
    for k, v in CATEGORY_ICONS.items():
        if k in cat_str:
            return v
    return cat_str

def upload_bytes_to_drive(file_bytes, mime_type="image/jpeg", prefix="receipt"):
    upload_url = st.secrets.get("drive_upload_url")
    if not upload_url:
        st.warning("⚠️ 'drive_upload_url' is not set in Streamlit Secrets.")
        return ""
    try:
        b64_image = base64.b64encode(file_bytes).decode("utf-8")
        ext = "png" if "png" in mime_type else "jpg"
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{prefix}_{timestamp}.{ext}"

        payload = {
            "image": b64_image,
            "mimeType": mime_type,
            "filename": filename
        }
        response = requests.post(upload_url, json=payload, timeout=45)
        if response.status_code == 200:
            try:
                res_data = response.json()
            except ValueError:
                st.error("Upload failed: Google Apps Script returned an invalid response. Please check your Web App deployment.")
                return ""
            if res_data.get("status") == "success":
                return res_data.get("url", "")
            else:
                st.error(f"Google Drive upload error: {res_data.get('message')}")
                return ""
        else:
            st.error(f"Upload failed (HTTP {response.status_code}).")
            return ""
    except Exception as e:
        st.error(f"Error uploading image: {e}")
        return ""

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
        err_msg = str(e)
        if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
            st.error("⚠️ Server busy (rate limit). Please wait 30 seconds and try again.")
        elif worksheet_name == "Settings":
            st.error(f"Error saving Settings: {e}. Make sure a tab named 'Settings' with headers 'Background URL' and 'Overlay' exists in your Google Sheet.")
        else:
            st.error(f"Error saving data: {e}")
        return False

# Load data from Google Sheets
df_all_records = load_data("Expenses", ["Date", "Category", "Amount (RM)", "Note", "Receipt"])
df_savings = load_data("Savings", ["Platform", "Savings Amount (RM)"])
df_debts = load_data("Debts", ["Debt Name", "Debt Amount (RM)"])
df_goals = load_data("Goals", ["Goal Name", "Target (RM)", "Current (RM)"])
df_budget = load_data("Budget", ["Budget Limit (RM)"])
df_settings = load_data("Settings", ["Background URL", "Overlay"])

# Load saved background settings
saved_bg_url = ""
saved_overlay = 0.65
if not df_settings.empty:
    raw_url = str(df_settings.iloc[0].get("Background URL", "") or "").strip()
    if raw_url and raw_url.lower() != "nan":
        saved_bg_url = raw_url
    try:
        val_ov = pd.to_numeric(df_settings.iloc[0].get("Overlay", 0.65), errors="coerce")
        if pd.notna(val_ov):
            saved_overlay = float(val_ov)
    except Exception:
        saved_overlay = 0.65

# Main Header
st.markdown("<div class='header-title-wrap'><div class='header-title'>💰 Money Manager</div></div>", unsafe_allow_html=True)

current_budget_limit = 1500.00
if not df_budget.empty and "Budget Limit (RM)" in df_budget.columns:
    try:
        current_budget_limit = float(df_budget.iloc[0]["Budget Limit (RM)"])
    except Exception:
        current_budget_limit = 1500.00

if not df_all_records.empty:
    mask_income = df_all_records["Category"].astype(str).str.startswith("💵 Income")
    df_income = df_all_records[mask_income].copy()
    df_expenses = df_all_records[~mask_income].copy()
else:
    df_income = pd.DataFrame(columns=["Date", "Category", "Amount (RM)", "Note", "Receipt"])
    df_expenses = pd.DataFrame(columns=["Date", "Category", "Amount (RM)", "Note", "Receipt"])

@st.dialog("ADD")
def quick_add_modal():
    q_type = st.radio("Transaction Type", ["Expense", "Income"], horizontal=True)
    q_col1, q_col2 = st.columns(2)
    q_date = q_col1.date_input("Date", datetime.date.today())
    q_amt = q_col2.number_input("Amount (RM)", min_value=0.01, step=1.0, format="%.2f")
    
    if q_type == "Expense":
        q_cat = st.selectbox("Category", EXPENSE_CATEGORIES)
    else:
        q_cat = st.selectbox("Source", INCOME_CATEGORIES)
        
    q_note = st.text_input("Note", placeholder="e.g., Lunch, Groceries, Grab")

    receipt_file = None
    with st.expander("📸 Attach Receipt (Optional)"):
        r_tab1, r_tab2 = st.tabs(["📁 Upload / HD Camera", "📷 Quick Snap"])
        with r_tab1:
            up_file = st.file_uploader(
                "Choose photo or take HD photo on phone",
                type=["jpg", "jpeg", "png", "webp"],
                key="modal_receipt_upload"
            )
        with r_tab2:
            cam_file = st.camera_input("Snap receipt", key="modal_receipt_cam")
        receipt_file = up_file if up_file is not None else cam_file
    
    if st.button("Save", use_container_width=True, type="primary"):
        receipt_url = ""
        if receipt_file is not None:
            with st.spinner("Uploading HD receipt to Google Drive..."):
                receipt_url = upload_bytes_to_drive(
                    receipt_file.getvalue(),
                    receipt_file.type or "image/jpeg",
                    prefix="receipt"
                )

        new_row = pd.DataFrame([{
            "Date": str(q_date),
            "Category": q_cat,
            "Amount (RM)": q_amt,
            "Note": q_note,
            "Receipt": receipt_url
        }])
        updated_records = pd.concat([df_all_records, new_row], ignore_index=True)
        if save_data(updated_records, "Expenses"):
            st.success("Transaction saved!")
            time.sleep(0.8)
            st.rerun()

total_savings = pd.to_numeric(df_savings["Savings Amount (RM)"], errors="coerce").fillna(0).sum() if not df_savings.empty else 0.0
total_debts = pd.to_numeric(df_debts["Debt Amount (RM)"], errors="coerce").fillna(0).sum() if not df_debts.empty else 0.0
net_worth = total_savings - total_debts

current_month = datetime.date.today().strftime("%Y-%m")
monthly_expenses = 0.0
monthly_income = 0.0

if not df_expenses.empty:
    df_exp_temp = df_expenses.copy()
    df_exp_temp["Amount (RM)"] = pd.to_numeric(df_exp_temp["Amount (RM)"], errors="coerce").fillna(0)
    df_exp_temp["Month"] = pd.to_datetime(df_exp_temp["Date"], errors="coerce").dt.to_period("M").astype(str)
    monthly_expenses = df_exp_temp[df_exp_temp["Month"] == current_month]["Amount (RM)"].sum()

if not df_income.empty:
    df_inc_temp = df_income.copy()
    df_inc_temp["Amount (RM)"] = pd.to_numeric(df_inc_temp["Amount (RM)"], errors="coerce").fillna(0)
    df_inc_temp["Month"] = pd.to_datetime(df_inc_temp["Date"], errors="coerce").dt.to_period("M").astype(str)
    monthly_income = df_inc_temp[df_inc_temp["Month"] == current_month]["Amount (RM)"].sum()

net_cashflow = monthly_income - monthly_expenses

# Sidebar Management Menu
st.sidebar.header("Management")
menu = st.sidebar.selectbox("Select Action", [
    "Add Expense", 
    "Add Income", 
    "Manage Savings", 
    "Manage Debts", 
    "Manage Goals", 
    "Set Monthly Budget",
    "Customize Background"
])

active_bg_source = fetch_image_as_data_uri(saved_bg_url) if saved_bg_url else ""
active_overlay = saved_overlay

if menu == "Add Expense":
    exp_date = st.sidebar.date_input("Date", datetime.date.today())
    exp_cat = st.sidebar.selectbox("Category", EXPENSE_CATEGORIES)
    exp_amt = st.sidebar.number_input("Amount (RM)", min_value=0.01, step=1.0, format="%.2f")
    exp_note = st.sidebar.text_input("Note", placeholder="e.g., Lunch")
    exp_receipt = st.sidebar.file_uploader("📸 Attach Receipt (Optional)", type=["jpg", "jpeg", "png", "webp"], key="sidebar_receipt_upload")
    
    if st.sidebar.button("💾 Save Expense", use_container_width=True):
        receipt_url = ""
        if exp_receipt is not None:
            with st.sidebar:
                with st.spinner("Uploading receipt..."):
                    receipt_url = upload_bytes_to_drive(
                        exp_receipt.getvalue(),
                        exp_receipt.type or "image/jpeg",
                        prefix="receipt"
                    )

        new_row = pd.DataFrame([{
            "Date": str(exp_date),
            "Category": exp_cat,
            "Amount (RM)": exp_amt,
            "Note": exp_note,
            "Receipt": receipt_url
        }])
        df_all_records = pd.concat([df_all_records, new_row], ignore_index=True)
        if save_data(df_all_records, "Expenses"):
            st.sidebar.success("Expense saved!")
            time.sleep(1)
            st.rerun()

elif menu == "Add Income":
    inc_date = st.sidebar.date_input("Date", datetime.date.today())
    inc_source = st.sidebar.selectbox("Income Source", INCOME_CATEGORIES)
    inc_amt = st.sidebar.number_input("Amount (RM)", min_value=0.01, step=10.0, format="%.2f")
    inc_note = st.sidebar.text_input("Note", placeholder="e.g., Monthly Salary")
    
    if st.sidebar.button("💾 Save Income", use_container_width=True):
        new_row = pd.DataFrame([{
            "Date": str(inc_date),
            "Category": inc_source,
            "Amount (RM)": inc_amt,
            "Note": inc_note,
            "Receipt": ""
        }])
        df_all_records = pd.concat([df_all_records, new_row], ignore_index=True)
        if save_data(df_all_records, "Expenses"):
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
        init_val = float(pd.to_numeric(df_savings.loc[df_savings["Platform"] == platform, "Savings Amount (RM)"].values[0], errors="coerce") or 0.0)
        
    sav_amt = st.sidebar.number_input("Current Balance (RM)", min_value=0.0, value=init_val, step=10.0, format="%.2f")
    st.sidebar.caption("Tip: Set to 0.00 to remove this platform.")
    
    if st.sidebar.button("💾 Update Savings", use_container_width=True):
        if platform:
            if not df_savings.empty and platform in df_savings["Platform"].values:
                df_savings.loc[df_savings["Platform"] == platform, "Savings Amount (RM)"] = sav_amt
            else:
                df_savings = pd.concat([df_savings, pd.DataFrame([{"Platform": platform, "Savings Amount (RM)": sav_amt}])], ignore_index=True)
            df_savings = df_savings[pd.to_numeric(df_savings["Savings Amount (RM)"], errors="coerce").fillna(0) > 0]
            if save_data(df_savings, "Savings"):
                st.sidebar.success("Savings updated!")
                time.sleep(1)
                st.rerun()

elif menu == "Manage Debts":
    debt_list = ["+ Add New Debt"] + (df_debts["Debt Name"].dropna().unique().tolist() if not df_debts.empty else [])
    sel_d = st.sidebar.selectbox("Select Debt", debt_list)
    
    if sel_d == "+ Add New Debt":
        debt_name = st.sidebar.text_input("New Debt Name", placeholder="e.g., Car Loan").strip()
        init_debt = 0.0
    else:
        debt_name = sel_d
        init_debt = float(pd.to_numeric(df_debts.loc[df_debts["Debt Name"] == debt_name, "Debt Amount (RM)"].values[0], errors="coerce") or 0.0)
        
    debt_amt = st.sidebar.number_input("Remaining Balance (RM)", min_value=0.0, value=init_debt, step=10.0, format="%.2f")
    st.sidebar.caption("Tip: Set to 0.00 once fully paid off.")
    
    if st.sidebar.button("💾 Update Debt", use_container_width=True):
        if debt_name:
            if not df_debts.empty and debt_name in df_debts["Debt Name"].values:
                df_debts.loc[df_debts["Debt Name"] == debt_name, "Debt Amount (RM)"] = debt_amt
            else:
                df_debts = pd.concat([df_debts, pd.DataFrame([{"Debt Name": debt_name, "Debt Amount (RM)": debt_amt}])], ignore_index=True)
            df_debts = df_debts[pd.to_numeric(df_debts["Debt Amount (RM)"], errors="coerce").fillna(0) > 0]
            if save_data(df_debts, "Debts"):
                st.sidebar.success("Debt updated!")
                time.sleep(1)
                st.rerun()

elif menu == "Manage Goals":
    goal_list = ["+ Add New Goal"] + (df_goals["Goal Name"].dropna().unique().tolist() if not df_goals.empty else [])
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
    
    if st.sidebar.button("💾 Save Goal", use_container_width=True):
        if goal_name:
            if not df_goals.empty and goal_name in df_goals["Goal Name"].values:
                df_goals.loc[df_goals["Goal Name"] == goal_name, ["Target (RM)", "Current (RM)"]] = [target_amt, curr_amt]
            else:
                df_goals = pd.concat([df_goals, pd.DataFrame([{"Goal Name": goal_name, "Target (RM)": target_amt, "Current (RM)": curr_amt}])], ignore_index=True)
            if save_data(df_goals, "Goals"):
                st.sidebar.success("Goal updated!")
                time.sleep(1)
                st.rerun()
            
    if sel_g != "+ Add New Goal":
        if st.sidebar.button("🗑️ Delete Goal", type="primary", use_container_width=True):
            df_goals = df_goals[df_goals["Goal Name"] != goal_name]
            if save_data(df_goals, "Goals"):
                st.sidebar.success("Goal deleted!")
                time.sleep(1)
                st.rerun()

elif menu == "Set Monthly Budget":
    new_budget = st.sidebar.number_input("Monthly Limit (RM)", min_value=10.0, value=current_budget_limit, step=50.0)
    if st.sidebar.button("💾 Save Budget", use_container_width=True):
        if save_data(pd.DataFrame([{"Budget Limit (RM)": new_budget}]), "Budget"):
            st.sidebar.success("Budget updated!")
            time.sleep(1)
            st.rerun()

elif menu == "Customize Background":
    bg_file = st.sidebar.file_uploader("🖼️ Upload Background Photo", type=["jpg", "jpeg", "png", "webp"], key="bg_uploader")
    active_overlay = st.sidebar.slider("Darkness Overlay (Readability)", min_value=0.0, max_value=0.90, value=saved_overlay, step=0.05)
    st.sidebar.caption("Higher darkness makes white text easier to read.")

    prepared_bg_bytes = None
    prepared_bg_mime = "image/jpeg"

    if bg_file is not None:
        prepared_bg_bytes, prepared_bg_mime = prepare_background_image(bg_file)
        if prepared_bg_bytes is not None:
            b64_preview = base64.b64encode(prepared_bg_bytes).decode("utf-8")
            active_bg_source = f"data:{prepared_bg_mime};base64,{b64_preview}"

    if st.sidebar.button("💾 Save Background", use_container_width=True, type="primary"):
        new_bg_url = saved_bg_url
        upload_ok = True

        if prepared_bg_bytes is not None:
            with st.sidebar:
                with st.spinner("Uploading background to Google Drive..."):
                    uploaded_url = upload_bytes_to_drive(prepared_bg_bytes, prepared_bg_mime, prefix="background")
                    if uploaded_url:
                        new_bg_url = uploaded_url
                    else:
                        upload_ok = False

        if upload_ok:
            if save_data(pd.DataFrame([{"Background URL": new_bg_url, "Overlay": active_overlay}]), "Settings"):
                st.sidebar.success("Background saved!")
                time.sleep(1)
                st.rerun()

    if saved_bg_url:
        if st.sidebar.button("🗑️ Reset to Default", use_container_width=True):
            if save_data(pd.DataFrame([{"Background URL": "", "Overlay": 0.65}]), "Settings"):
                st.sidebar.success("Background reset!")
                time.sleep(1)
                st.rerun()

# Apply Background CSS
apply_custom_background(active_bg_source, active_overlay)

# Main Navigation Tabs
tab_home, tab_tx, tab_analytics, tab_goals, tab_assets = st.tabs([
    "Home", 
    "History", 
    "Analytics", 
    "Goals", 
    "Portfolio"
])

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

    if st.button("New Transaction", use_container_width=True, type="primary"):
        quick_add_modal()

with tab_tx:
    st.subheader("📝 Transaction History")
    df_display = df_all_records.copy()
    if not df_display.empty:
        df_display["Category"] = df_display["Category"].apply(format_category_icon)
        df_display["Receipt"] = df_display["Receipt"].fillna("").astype(str).replace("nan", "")
    
    edited_records = st.data_editor(
        df_display, 
        num_rows="dynamic", 
        use_container_width=True, 
        hide_index=True,
        column_config={
            "Date": "Date",
            "Category": "Category",
            "Amount (RM)": st.column_config.NumberColumn("Amount (RM)", format="RM %.2f"),
            "Note": "Note",
            "Receipt": st.column_config.LinkColumn("Receipt", display_text="🧾 View")
        },
        key="editor_transactions"
    )
    if st.button("💾 Save Changes", use_container_width=True):
        if save_data(edited_records.dropna(how="all"), "Expenses"):
            st.success("Records updated successfully!")
            time.sleep(1)
            st.rerun()

with tab_analytics:
    if not df_expenses.empty and "Date" in df_expenses.columns:
        df_exp_an = df_expenses.copy()
        df_exp_an["Category"] = df_exp_an["Category"].apply(format_category_icon)
        df_exp_an["Amount (RM)"] = pd.to_numeric(df_exp_an["Amount (RM)"], errors="coerce").fillna(0)
        df_exp_an["Month"] = pd.to_datetime(df_exp_an["Date"], errors="coerce").dt.to_period("M").astype(str)
        month_list = sorted(df_exp_an["Month"].dropna().unique(), reverse=True)
        
        if len(month_list) > 0:
            sel_month = st.selectbox("Select Month", month_list, label_visibility="collapsed")
            df_filtered = df_exp_an[df_exp_an["Month"] == sel_month]
            total_sel_month = df_filtered["Amount (RM)"].sum()
            
            st.markdown(f"<p style='margin-bottom:8px; font-size:14px; font-weight:700; text-align:center;'>Total Expenses ({sel_month}): RM {total_sel_month:,.2f}</p>", unsafe_allow_html=True)
            
            sub_tab_category, sub_tab_trend = st.tabs(["📊 Category Breakdown", "📈 Monthly Trend"])
            
            with sub_tab_category:
                cat_sum = df_filtered.groupby("Category")["Amount (RM)"].sum().reset_index().sort_values(by="Amount (RM)", ascending=False)
                c_chart, c_table = st.columns([1.1, 1])
                with c_chart:
                    if not cat_sum.empty and cat_sum["Amount (RM)"].sum() > 0:
                        fig, ax = plt.subplots(figsize=(4.0, 3.0))
                        clean_labels = [k.split(" ", 1)[-1] if " " in k else k for k in cat_sum["Category"]]
                        ax.pie(cat_sum["Amount (RM)"], labels=clean_labels, autopct="%1.0f%%", startangle=140, colors=plt.cm.Set3.colors, textprops={'fontsize': 8})
                        ax.axis("equal")
                        plt.tight_layout()
                        st.pyplot(fig)
                        plt.close(fig)
                with c_table:
                    st.dataframe(
                        cat_sum, 
                        hide_index=True, 
                        use_container_width=True
                    )
            
            with sub_tab_trend:
                st.markdown("<p style='margin:0 0 6px 0; font-size:13px; font-weight:700; text-align:center;'>Monthly Spending Pattern</p>", unsafe_allow_html=True)
                monthly_trend = df_exp_an.groupby("Month")["Amount (RM)"].sum().reset_index().sort_values(by="Month")
                fig2, ax2 = plt.subplots(figsize=(6.5, 2.5))
                ax2.plot(monthly_trend["Month"], monthly_trend["Amount (RM)"], marker="o", color="#4da6ff", linewidth=2)
                ax2.fill_between(monthly_trend["Month"], monthly_trend["Amount (RM)"], color="#4da6ff", alpha=0.1)
                ax2.set_ylabel("RM", fontsize=8)
                ax2.tick_params(axis='both', which='major', labelsize=8)
                ax2.grid(True, linestyle="--", alpha=0.4)
                plt.tight_layout()
                st.pyplot(fig2)
                plt.close(fig2)
        else:
            st.info("No valid date records available.")
    else:
        st.info("No expense data yet. Add your first expense to view analytics.")

with tab_goals:
    st.subheader("🎯 Savings Goals (Sinking Funds)")
    if not df_goals.empty:
        for _, row in df_goals.iterrows():
            g_name = row.get("Goal Name", "Goal")
            curr = float(pd.to_numeric(row.get("Current (RM)", 0), errors="coerce") or 0.0)
            target = float(pd.to_numeric(row.get("Target (RM)", 1), errors="coerce") or 1.0)
            target = max(target, 1.0)
            pct = (curr / target) * 100
            
            status_badge = "🎉 ACHIEVED!" if pct >= 100 else f"({pct:.1f}%)"
            st.write(f"**{g_name}**: RM {curr:,.2f} / RM {target:,.2f} **{status_badge}**")
            st.progress(min(curr / target, 1.0))
    else:
        st.info("No savings goals set yet. Open the sidebar menu to create one.")

with tab_assets:
    st.subheader("🏦 Assets & Liabilities")
    c1, c2 = st.columns(2)
    with c1:
        st.write("**💰 Savings by Platform**")
        st.dataframe(
            df_savings.rename(columns={"Savings Amount (RM)": "Balance (RM)"}), 
            hide_index=True, 
            use_container_width=True
        )
    with c2:
        st.write("**📉 Liabilities / Debts**")
        st.dataframe(
            df_debts.rename(columns={"Debt Amount (RM)": "Balance (RM)"}), 
            hide_index=True, 
            use_container_width=True
        )
