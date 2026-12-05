import streamlit as st
import pandas as pd
import datetime
import time
import matplotlib.pyplot as plt
from streamlit_gsheets import GSheetsConnection

st.set_page_config(page_title="Pengurus Wang Pintar PRO", page_icon="💰", layout="wide")

conn = st.connection("gsheets", type=GSheetsConnection)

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
            st.error("⚠️ Google Sheets sedang sibuk (had kuota seminit). Sila tunggu 30 saat dan cuba lagi.")
        else:
            st.error(f"Ralat semasa menyimpan: {e}")
        return False

# Muat semua data
df_expenses = load_data("Perbelanjaan", ["Tarikh", "Kategori", "Jumlah (RM)", "Nota"])
df_savings = load_data("Simpanan", ["Platform", "Jumlah Simpanan (RM)"])
df_debts = load_data("Hutang", ["Nama Hutang", "Jumlah Hutang (RM)"])
df_goals = load_data("Matlamat", ["Nama Matlamat", "Sasaran (RM)", "Semasa (RM)"])
df_budget = load_data("Bajet", ["Had Bajet (RM)"])

had_bajet_semasa = 1500.00
if not df_budget.empty and "Had Bajet (RM)" in df_budget.columns:
    try:
        had_bajet_semasa = float(df_budget.iloc[0]["Had Bajet (RM)"])
    except Exception:
        had_bajet_semasa = 1500.00

st.title("💰 Pengurus Wang Pintar PRO v2.0")

# --- SIDEBAR: INPUT & KEMAS KINI ---
st.sidebar.header("➕ Tambah & Kemas Kini")
menu = st.sidebar.selectbox("Pilih Tindakan", [
    "Tambah Perbelanjaan", 
    "Urus Simpanan", 
    "Urus Hutang", 
    "Urus Matlamat Simpanan", 
    "Tetapkan Had Bajet"
])

if menu == "Tambah Perbelanjaan":
    tarikh = st.sidebar.date_input("Tarikh", datetime.date.today())
    kategori = st.sidebar.selectbox("Kategori", [
        "Makanan & Minuman", "Ansuran & Sewa", "Utiliti & Bil", 
        "Pengangkutan", "Hiburan", "Kesihatan", "Beli-belah", "Lain-lain"
    ])
    jumlah = st.sidebar.number_input("Jumlah (RM)", min_value=0.01, step=1.0, format="%.2f")
    nota = st.sidebar.text_input("Nota / Catatan", placeholder="cth: Makan tengah hari")
    
    if st.sidebar.button("➕ Simpan Perbelanjaan", use_container_width=True):
        new_row = pd.DataFrame([{"Tarikh": str(tarikh), "Kategori": kategori, "Jumlah (RM)": jumlah, "Nota": nota}])
        df_expenses = pd.concat([df_expenses, new_row], ignore_index=True)
        if save_data(df_expenses, "Perbelanjaan"):
            st.sidebar.success("Berjaya disimpan!")
            time.sleep(1)
            st.rerun()

elif menu == "Urus Simpanan":
    senarai_platform = ["+ Tambah Platform Baharu"] + (df_savings["Platform"].dropna().unique().tolist() if not df_savings.empty else [])
    pilihan_p = st.sidebar.selectbox("Pilih Platform", senarai_platform)
    
    if pilihan_p == "+ Tambah Platform Baharu":
        platform = st.sidebar.text_input("Nama Platform Baharu", placeholder="cth: ASB, Tabung Haji").strip()
        nilai_asal = 0.0
    else:
        platform = pilihan_p
        nilai_asal = float(pd.to_numeric(df_savings.loc[df_savings["Platform"] == platform, "Jumlah Simpanan (RM)"].values[0], errors="coerce") or 0.0)
        
    jumlah_simpanan = st.sidebar.number_input("Jumlah Simpanan Semasa (RM)", min_value=0.0, value=nilai_asal, step=10.0, format="%.2f")
    st.sidebar.caption("💡 Tip: Masukkan RM 0.00 jika ingin memadam platform ini.")
    
    if st.sidebar.button("💾 Kemas Kini Simpanan", use_container_width=True):
        if platform:
            if not df_savings.empty and platform in df_savings["Platform"].values:
                df_savings.loc[df_savings["Platform"] == platform, "Jumlah Simpanan (RM)"] = jumlah_simpanan
            else:
                df_savings = pd.concat([df_savings, pd.DataFrame([{"Platform": platform, "Jumlah Simpanan (RM)": jumlah_simpanan}])], ignore_index=True)
            df_savings = df_savings[pd.to_numeric(df_savings["Jumlah Simpanan (RM)"], errors="coerce").fillna(0) > 0]
            if save_data(df_savings, "Simpanan"):
                st.sidebar.success("Simpanan dikemas kini!")
                time.sleep(1)
                st.rerun()
        else:
            st.sidebar.warning("Sila masukkan nama platform.")

elif menu == "Urus Hutang":
    senarai_hutang = ["+ Tambah Hutang Baharu"] + (df_debts["Nama Hutang"].dropna().unique().tolist() if not df_debts.empty else [])
    pilihan_h = st.sidebar.selectbox("Pilih Hutang", senarai_hutang)
    
    if pilihan_h == "+ Tambah Hutang Baharu":
        nama_hutang = st.sidebar.text_input("Nama Hutang Baharu", placeholder="cth: PTPTN, Kereta").strip()
        baki_asal = 0.0
    else:
        nama_hutang = pilihan_h
        baki_asal = float(pd.to_numeric(df_debts.loc[df_debts["Nama Hutang"] == nama_hutang, "Jumlah Hutang (RM)"].values[0], errors="coerce") or 0.0)
        
    jumlah_hutang = st.sidebar.number_input("Baki Hutang Semasa (RM)", min_value=0.0, value=baki_asal, step=10.0, format="%.2f")
    st.sidebar.caption("💡 Tip: Masukkan RM 0.00 jika hutang telah selesai dibayar.")
    
    if st.sidebar.button("💾 Kemas Kini Hutang", use_container_width=True):
        if nama_hutang:
            if not df_debts.empty and nama_hutang in df_debts["Nama Hutang"].values:
                df_debts.loc[df_debts["Nama Hutang"] == nama_hutang, "Jumlah Hutang (RM)"] = jumlah_hutang
            else:
                df_debts = pd.concat([df_debts, pd.DataFrame([{"Nama Hutang": nama_hutang, "Jumlah Hutang (RM)": jumlah_hutang}])], ignore_index=True)
            df_debts = df_debts[pd.to_numeric(df_debts["Jumlah Hutang (RM)"], errors="coerce").fillna(0) > 0]
            if save_data(df_debts, "Hutang"):
                st.sidebar.success("Hutang dikemas kini!")
                time.sleep(1)
                st.rerun()
        else:
            st.sidebar.warning("Sila masukkan nama hutang.")

elif menu == "Urus Matlamat Simpanan":
    senarai_matlamat = ["+ Tambah Matlamat Baharu"] + (df_goals["Nama Matlamat"].dropna().unique().tolist() if not df_goals.empty else [])
    pilihan_m = st.sidebar.selectbox("Pilih Matlamat", senarai_matlamat)
    
    if pilihan_m == "+ Tambah Matlamat Baharu":
        nama_matlamat = st.sidebar.text_input("Nama Matlamat Baharu", placeholder="cth: Tabung Kecemasan").strip()
        sasaran_asal, semasa_asal = 1000.0, 0.0
    else:
        nama_matlamat = pilihan_m
        baris = df_goals.loc[df_goals["Nama Matlamat"] == nama_matlamat].iloc[0]
        sasaran_asal = float(pd.to_numeric(baris.get("Sasaran (RM)", 1000.0), errors="coerce") or 1000.0)
        semasa_asal = float(pd.to_numeric(baris.get("Semasa (RM)", 0.0), errors="coerce") or 0.0)
        
    sasaran = st.sidebar.number_input("Sasaran (RM)", min_value=1.0, value=sasaran_asal, step=50.0, format="%.2f")
    semasa = st.sidebar.number_input("Terkumpul Semasa (RM)", min_value=0.0, value=semasa_asal, step=10.0, format="%.2f")
    
    if st.sidebar.button("💾 Simpan Matlamat", use_container_width=True):
        if nama_matlamat:
            if not df_goals.empty and nama_matlamat in df_goals["Nama Matlamat"].values:
                df_goals.loc[df_goals["Nama Matlamat"] == nama_matlamat, ["Sasaran (RM)", "Semasa (RM)"]] = [sasaran, semasa]
            else:
                df_goals = pd.concat([df_goals, pd.DataFrame([{"Nama Matlamat": nama_matlamat, "Sasaran (RM)": sasaran, "Semasa (RM)": semasa}])], ignore_index=True)
            if save_data(df_goals, "Matlamat"):
                st.sidebar.success("Matlamat dikemas kini!")
                time.sleep(1)
                st.rerun()
        else:
            st.sidebar.warning("Sila masukkan nama matlamat.")
            
    # Butang khas untuk memadam matlamat yang telah dicapai / tidak diperlukan
    if pilihan_m != "+ Tambah Matlamat Baharu":
        if st.sidebar.button("🗑️ Padam Matlamat Ini", type="primary", use_container_width=True):
            df_goals = df_goals[df_goals["Nama Matlamat"] != nama_matlamat]
            if save_data(df_goals, "Matlamat"):
                st.sidebar.success(f"Matlamat '{nama_matlamat}' telah dipadam!")
                time.sleep(1)
                st.rerun()

elif menu == "Tetapkan Had Bajet":
    had_baru = st.sidebar.number_input("Had Sebulan (RM)", min_value=10.0, value=had_bajet_semasa, step=50.0)
    if st.sidebar.button("💾 Simpan Had Bajet", use_container_width=True):
        if save_data(pd.DataFrame([{"Had Bajet (RM)": had_baru}]), "Bajet"):
            st.sidebar.success("Bajet dikemas kini!")
            time.sleep(1)
            st.rerun()

# --- DASHBOARD UTAMA ---
total_savings = pd.to_numeric(df_savings["Jumlah Simpanan (RM)"], errors="coerce").fillna(0).sum() if not df_savings.empty else 0.0
total_debts = pd.to_numeric(df_debts["Jumlah Hutang (RM)"], errors="coerce").fillna(0).sum() if not df_debts.empty else 0.0
net_worth = total_savings - total_debts

col1, col2, col3 = st.columns(3)
col1.metric("💰 Jumlah Simpanan", f"RM {total_savings:,.2f}")
col2.metric("📉 Jumlah Hutang", f"RM {total_debts:,.2f}")
col3.metric("⚖️ Nilai Bersih (Net Worth)", f"RM {net_worth:,.2f}")

st.divider()

# Status Bajet Bulanan
sekarang = datetime.date.today().strftime("%Y-%m")
belanja_bulan_ini = 0.0
if not df_expenses.empty and "Jumlah (RM)" in df_expenses.columns and "Tarikh" in df_expenses.columns:
    df_exp_temp = df_expenses.copy()
    df_exp_temp["Jumlah (RM)"] = pd.to_numeric(df_exp_temp["Jumlah (RM)"], errors="coerce").fillna(0)
    df_exp_temp["Bulan"] = pd.to_datetime(df_exp_temp["Tarikh"], errors="coerce").dt.to_period("M").astype(str)
    belanja_bulan_ini = df_exp_temp[df_exp_temp["Bulan"] == sekarang]["Jumlah (RM)"].sum()

peratus_bajet = (belanja_bulan_ini / had_bajet_semasa) * 100 if had_bajet_semasa > 0 else 0
baki_bajet = had_bajet_semasa - belanja_bulan_ini

if peratus_bajet >= 100:
    st.error(f"🚨 Melebihi Bajet: {peratus_bajet:.1f}% (RM {belanja_bulan_ini:,.2f} / RM {had_bajet_semasa:,.2f}) | Terlebih: RM {abs(baki_bajet):,.2f}")
elif peratus_bajet >= 80:
    st.warning(f"⚠️ Hampir Had Bajet: {peratus_bajet:.1f}% (RM {belanja_bulan_ini:,.2f} / RM {had_bajet_semasa:,.2f}) | Baki: RM {baki_bajet:,.2f}")
else:
    st.success(f"✅ Bajet Selamat: {peratus_bajet:.1f}% (RM {belanja_bulan_ini:,.2f} / RM {had_bajet_semasa:,.2f}) | Baki boleh guna: RM {baki_bajet:,.2f}")
st.progress(min(peratus_bajet / 100.0, 1.0))

# --- TAB ANALISIS & PENGURUSAN ---
tab1, tab2, tab3, tab4 = st.tabs(["📝 Rekod Perbelanjaan", "📈 Analisis Bulanan", "🎯 Matlamat", "🏦 Simpanan & Hutang"])

with tab1:
    st.subheader("Senarai Perbelanjaan (Boleh Edit & Padam)")
    st.caption("💡 Tip: Klik pada sel untuk ubah nilai, atau tandakan kotak di sebelah kiri baris dan tekan ikon tong sampah (Delete) di penjuru atas kanan jadual untuk memadam rekod. Kemudian klik 'Simpan Perubahan'.")
    
    edited_expenses = st.data_editor(
        df_expenses, 
        num_rows="dynamic", 
        use_container_width=True, 
        hide_index=True,
        key="editor_belanja"
    )
    if st.button("💾 Simpan Perubahan Rekod Perbelanjaan"):
        if save_data(edited_expenses.dropna(how="all"), "Perbelanjaan"):
            st.success("Perubahan jadual perbelanjaan telah disimpan!")
            time.sleep(1)
            st.rerun()

with tab2:
    if not df_expenses.empty and "Tarikh" in df_expenses.columns:
        df_exp_an = df_expenses.copy()
        df_exp_an["Jumlah (RM)"] = pd.to_numeric(df_exp_an["Jumlah (RM)"], errors="coerce").fillna(0)
        df_exp_an["Bulan"] = pd.to_datetime(df_exp_an["Tarikh"], errors="coerce").dt.to_period("M").astype(str)
        bulan_list = sorted(df_exp_an["Bulan"].dropna().unique(), reverse=True)

        if len(bulan_list) > 0:
            pilihan_bulan = st.selectbox("Pilih Bulan Analisis", bulan_list)
            df_filtered = df_exp_an[df_exp_an["Bulan"] == pilihan_bulan]
            jumlah_bulan_pilihan = df_filtered["Jumlah (RM)"].sum()

            st.markdown(f"#### 📅 Jumlah Perbelanjaan ({pilihan_bulan}): **RM {jumlah_bulan_pilihan:,.2f}**")

            cat_sum = df_filtered.groupby("Kategori")["Jumlah (RM)"].sum().reset_index().sort_values(by="Jumlah (RM)", ascending=False)

            c_chart, c_table = st.columns([1.2, 1])
            with c_chart:
                if not cat_sum.empty and cat_sum["Jumlah (RM)"].sum() > 0:
                    fig, ax = plt.subplots(figsize=(5, 4))
                    ax.pie(cat_sum["Jumlah (RM)"], labels=cat_sum["Kategori"], autopct="%1.1f%%", startangle=140, colors=plt.cm.Set3.colors)
                    ax.axis("equal")
                    st.pyplot(fig)
            with c_table:
                st.dataframe(cat_sum, hide_index=True, use_container_width=True)
        else:
            st.info("Tiada rekod tarikh yang sah untuk dianalisis.")
    else:
        st.info("Sila masukkan data perbelanjaan terlebih dahulu.")

with tab3:
    st.subheader("🎯 Kemajuan Tabung Matlamat")
    if not df_goals.empty:
        for idx, row in df_goals.iterrows():
            nama_m = row.get("Nama Matlamat", "Matlamat")
            curr = float(pd.to_numeric(row.get("Semasa (RM)", 0), errors="coerce") or 0.0)
            target = float(pd.to_numeric(row.get("Sasaran (RM)", 1), errors="coerce") or 1.0)
            target = max(target, 1.0)
            pct = (curr / target) * 100

            status_emoji = "🎉 (TERCAPAI!)" if pct >= 100 else f"({pct:.1f}%)"
            st.write(f"**{nama_m}**: RM {curr:,.2f} / RM {target:,.2f} **{status_emoji}**")
            st.progress(min(curr / target, 1.0))
        st.caption("💡 Untuk memadam matlamat yang telah tercapai, pilih 'Urus Matlamat Simpanan' di menu sebelah kiri, pilih nama matlamat tersebut dan klik 'Padam Matlamat Ini'.")
    else:
        st.info("Tiada matlamat simpanan lagi. Tambah di menu sebelah kiri.")

with tab4:
    c1, c2 = st.columns(2)
    with c1:
        st.write("### 🏦 Senarai Simpanan")
        st.dataframe(df_savings, hide_index=True, use_container_width=True)
    with c2:
        st.write("### 📉 Senarai Hutang")
        st.dataframe(df_debts, hide_index=True, use_container_width=True)
