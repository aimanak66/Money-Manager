import streamlit as st
import pandas as pd
import datetime
import matplotlib.pyplot as plt
from streamlit_gsheets import GSheetsConnection

st.set_page_config(page_title="Pengurus Wang Pintar PRO", page_icon="💰", layout="wide")

# Sambungan ke Google Sheets
conn = st.connection("gsheets", type=GSheetsConnection)

def load_data(worksheet_name, columns):
    try:
        df = conn.read(worksheet=worksheet_name, ttl=0)
        if df.empty or len(df.columns) == 0:
            return pd.DataFrame(columns=columns)
        return df.dropna(how="all")
    except Exception:
        return pd.DataFrame(columns=columns)

def save_data(df, worksheet_name):
    conn.update(worksheet=worksheet_name, data=df)
    st.cache_data.clear()

# Muat semua data
df_expenses = load_data("Perbelanjaan", ["Tarikh", "Kategori", "Jumlah (RM)", "Nota"])
df_savings = load_data("Simpanan", ["Platform", "Jumlah Simpanan (RM)"])
df_debts = load_data("Hutang", ["Nama Hutang", "Jumlah Hutang (RM)"])
df_goals = load_data("Matlamat", ["Nama Matlamat", "Sasaran (RM)", "Semasa (RM)"])
df_budget = load_data("Bajet", ["Had Bajet (RM)"])

had_bajet_semasa = float(df_budget.iloc[0]["Had Bajet (RM)"]) if not df_budget.empty else 1500.00

st.title("💰 Pengurus Wang Pintar PRO (Cloud)")

# --- SIDEBAR: INPUT DATA ---
st.sidebar.header("➕ Tambah & Kemas Kini")
menu = st.sidebar.selectbox("Pilih Tindakan", [
    "Tambah Perbelanjaan", "Urus Simpanan", "Urus Hutang", "Urus Matlamat Simpanan", "Tetapkan Had Bajet"
])

if menu == "Tambah Perbelanjaan":
    tarikh = st.sidebar.date_input("Tarikh", datetime.date.today())
    kategori = st.sidebar.selectbox("Kategori", ["Makanan & Minuman", "Ansuran & Sewa", "Utiliti & Bil", "Pengangkutan", "Hiburan", "Kesihatan", "Lain-lain"])
    jumlah = st.sidebar.number_input("Jumlah (RM)", min_value=0.01, step=1.0, format="%.2f")
    nota = st.sidebar.text_input("Nota / Catatan", placeholder="cth: Makan malam")
    if st.sidebar.button("Simpan Perbelanjaan"):
        new_row = pd.DataFrame([{"Tarikh": str(tarikh), "Kategori": kategori, "Jumlah (RM)": jumlah, "Nota": nota}])
        df_expenses = pd.concat([df_expenses, new_row], ignore_index=True)
        save_data(df_expenses, "Perbelanjaan")
        st.sidebar.success("Disimpan ke Google Sheets!")
        st.rerun()

elif menu == "Urus Simpanan":
    platform = st.sidebar.text_input("Nama Platform", placeholder="cth: ASB, Tabung Haji")
    jumlah_simpanan = st.sidebar.number_input("Jumlah Simpanan (RM)", min_value=0.0, step=10.0, format="%.2f")
    if st.sidebar.button("Kemas Kini Simpanan"):
        if not df_savings.empty and platform in df_savings["Platform"].values:
            df_savings.loc[df_savings["Platform"] == platform, "Jumlah Simpanan (RM)"] = jumlah_simpanan
        else:
            df_savings = pd.concat([df_savings, pd.DataFrame([{"Platform": platform, "Jumlah Simpanan (RM)": jumlah_simpanan}])], ignore_index=True)
        df_savings = df_savings[df_savings["Jumlah Simpanan (RM)"].astype(float) > 0]
        save_data(df_savings, "Simpanan")
        st.sidebar.success("Simpanan dikemas kini!")
        st.rerun()

elif menu == "Urus Hutang":
    nama_hutang = st.sidebar.text_input("Nama Hutang", placeholder="cth: PTPTN, Kereta")
    jumlah_hutang = st.sidebar.number_input("Baki Hutang (RM)", min_value=0.0, step=10.0, format="%.2f")
    if st.sidebar.button("Kemas Kini Hutang"):
        if not df_debts.empty and nama_hutang in df_debts["Nama Hutang"].values:
            df_debts.loc[df_debts["Nama Hutang"] == nama_hutang, "Jumlah Hutang (RM)"] = jumlah_hutang
        else:
            df_debts = pd.concat([df_debts, pd.DataFrame([{"Nama Hutang": nama_hutang, "Jumlah Hutang (RM)": jumlah_hutang}])], ignore_index=True)
        df_debts = df_debts[df_debts["Jumlah Hutang (RM)"].astype(float) > 0]
        save_data(df_debts, "Hutang")
        st.sidebar.success("Hutang dikemas kini!")
        st.rerun()

elif menu == "Urus Matlamat Simpanan":
    nama_matlamat = st.sidebar.text_input("Nama Matlamat", placeholder="cth: Tabung Kecemasan")
    sasaran = st.sidebar.number_input("Sasaran (RM)", min_value=1.0, step=50.0, format="%.2f")
    semasa = st.sidebar.number_input("Terkumpul Semasa (RM)", min_value=0.0, step=10.0, format="%.2f")
    if st.sidebar.button("Simpan Matlamat"):
        if not df_goals.empty and nama_matlamat in df_goals["Nama Matlamat"].values:
            df_goals.loc[df_goals["Nama Matlamat"] == nama_matlamat, ["Sasaran (RM)", "Semasa (RM)"]] = [sasaran, semasa]
        else:
            df_goals = pd.concat([df_goals, pd.DataFrame([{"Nama Matlamat": nama_matlamat, "Sasaran (RM)": sasaran, "Semasa (RM)": semasa}])], ignore_index=True)
        save_data(df_goals, "Matlamat")
        st.sidebar.success("Matlamat dikemas kini!")
        st.rerun()

elif menu == "Tetapkan Had Bajet":
    had_baru = st.sidebar.number_input("Had Sebulan (RM)", min_value=10.0, value=had_bajet_semasa, step=50.0)
    if st.sidebar.button("Simpan Had Bajet"):
        save_data(pd.DataFrame([{"Had Bajet (RM)": had_baru}]), "Bajet")
        st.sidebar.success("Bajet dikemas kini!")
        st.rerun()

# --- DASHBOARD UTAMA ---
total_savings = df_savings["Jumlah Simpanan (RM)"].astype(float).sum() if not df_savings.empty else 0.0
total_debts = df_debts["Jumlah Hutang (RM)"].astype(float).sum() if not df_debts.empty else 0.0
net_worth = total_savings - total_debts

col1, col2, col3 = st.columns(3)
col1.metric("💰 Jumlah Simpanan", f"RM {total_savings:,.2f}")
col2.metric("📉 Jumlah Hutang", f"RM {total_debts:,.2f}")
col3.metric("⚖️ Nilai Bersih (Net Worth)", f"RM {net_worth:,.2f}")

st.divider()

# Status Had Bajet
sekarang = datetime.date.today().strftime("%Y-%m")
belanja_bulan_ini = 0.0
if not df_expenses.empty:
    df_expenses["Jumlah (RM)"] = df_expenses["Jumlah (RM)"].astype(float)
    df_exp_temp = df_expenses.copy()
    df_exp_temp["Bulan"] = pd.to_datetime(df_exp_temp["Tarikh"]).dt.to_period("M").astype(str)
    belanja_bulan_ini = df_exp_temp[df_exp_temp["Bulan"] == sekarang]["Jumlah (RM)"].sum()

peratus_bajet = (belanja_bulan_ini / had_bajet_semasa) * 100 if had_bajet_semasa > 0 else 0
if peratus_bajet >= 100:
    st.error(f"🚨 Melebihi Bajet: {peratus_bajet:.1f}% (RM {belanja_bulan_ini:,.2f} / RM {had_bajet_semasa:,.2f})")
elif peratus_bajet >= 80:
    st.warning(f"⚠️ Hampir Had Bajet: {peratus_bajet:.1f}% (RM {belanja_bulan_ini:,.2f} / RM {had_bajet_semasa:,.2f})")
else:
    st.success(f"✅ Bajet Selamat: {peratus_bajet:.1f}% (RM {belanja_bulan_ini:,.2f} / RM {had_bajet_semasa:,.2f})")
st.progress(min(peratus_bajet / 100.0, 1.0))

# Tab Analisis
tab1, tab2, tab3, tab4 = st.tabs(["📝 Perbelanjaan", "📈 Analisis Bulanan", "🎯 Matlamat", "🏦 Simpanan & Hutang"])

with tab1:
    st.dataframe(df_expenses, use_container_width=True)

with tab2:
    if not df_expenses.empty:
        df_expenses["Bulan"] = pd.to_datetime(df_expenses["Tarikh"]).dt.to_period("M").astype(str)
        pilihan_bulan = st.selectbox("Pilih Bulan", sorted(df_expenses["Bulan"].unique(), reverse=True))
        df_filtered = df_expenses[df_expenses["Bulan"] == pilihan_bulan]
        cat_sum = df_filtered.groupby("Kategori")["Jumlah (RM)"].sum().reset_index()
        st.dataframe(cat_sum, hide_index=True, use_container_width=True)

with tab3:
    if not df_goals.empty:
        for _, row in df_goals.iterrows():
            curr, target = float(row["Semasa (RM)"]), float(row["Sasaran (RM)"])
            st.write(f"**{row['Nama Matlamat']}**: RM {curr:,.2f} / RM {target:,.2f}")
            st.progress(min(curr / target, 1.0))

with tab4:
    c1, c2 = st.columns(2)
    c1.write("**Simpanan**")
    c1.dataframe(df_savings, hide_index=True, use_container_width=True)
    c2.write("**Hutang**")
    c2.dataframe(df_debts, hide_index=True, use_container_width=True)