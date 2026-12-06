import streamlit as st
import pandas as pd
import datetime
import time
import matplotlib.pyplot as plt
from streamlit_gsheets import GSheetsConnection

# Konfigurasi Halaman Streamlit
st.set_page_config(page_title="Money Manager", page_icon="💰", layout="wide")

# Custom CSS untuk pengoptimuman fon Roboto, susun atur Grid 2 Kolum, dan Tajuk di Tengah
st.markdown("""
    <link href="https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;700&display=swap" rel="stylesheet">
    <style>
    /* Gunakan fon Roboto untuk semua elemen */
    html, body, [class*="css"], .stMarkdown, p, div {
        font-family: 'Roboto', sans-serif !important;
    }
    
    /* Rekabentuk Tajuk Utama di Tengah & Atas */
    .header-title {
        text-align: center !important;
        font-size: 28px !important;
        font-weight: 700 !important;
        color: #ffffff;
        margin-top: -30px !important;
        margin-bottom: 20px !important;
    }
    .metric-container {
        background-color: #1e1e1e;
        border-radius: 8px;
        padding: 8px 10px;
        margin-bottom: 5px;
        border: 1px solid #333;
        box-shadow: 0 1px 3px rgba(0,0,0,0.2);
    }
    .metric-label {
        font-size: 9px !important;
        color: #9e9e9e;
        text-transform: uppercase;
        font-weight: 500;
        letter-spacing: 0.5px;
    }
    .metric-value {
        font-size: 14px !important;
        font-weight: 700;
        color: #ffffff;
        margin-top: 1px;
    }
    </style>
    """, unsafe_allow_html=True)

# --- SISTEM PIN KESELAMATAN (PROFESIONAL & SULIT) ---
def periksa_kata_laluan():
    # Mengambil PIN terus dari Secrets tanpa meletakkan sebarang nilai default di sini
    KATA_LALUAN_RAHSIA = st.secrets.get("password")
    
    # Jika anda belum menetapkan password di Secrets, sistem akan memaklumkan anda
    if not KATA_LALUAN_RAHSIA:
        st.error("🔑 Ralat Keselamatan: Sila tetapkan pemboleh ubah 'password' di dalam ruangan Secrets Streamlit Cloud terlebih dahulu.")
        st.stop()
        
    if "autentikasi" not in st.session_state:
        st.session_state["autentikasi"] = False

    if not st.session_state["autentikasi"]:
        st.markdown('<div class="header-title">💰 Money Manager</div>', unsafe_allow_html=True)
        st.subheader("🔒 Sila Masukkan PIN Keselamatan")
        pin_input = st.text_input("PIN", type="password", label_visibility="collapsed")
        if st.button("Log Masuk", use_container_width=True):
            if pin_input == str(KATA_LALUAN_RAHSIA):
                st.session_state["autentikasi"] = True
                st.rerun()
            else:
                st.error("PIN tidak sah! Akses ditolak.")
        st.stop()  # Menyekat semua proses seterusnya jika belum login

# Jalankan semakan keselamatan PIN
periksa_kata_laluan()

# --- SAMBUNGAN GOOGLE SHEETS ---
conn = st.connection("gsheets", type=GSheetsConnection)

# Kamus Ikon Kategori Dinamik
IKON_KATEGORI = {
    "Makanan & Minuman": "🍔 Makanan & Minuman",
    "Ansuran & Sewa": "🏠 Ansuran & Sewa",
    "Utiliti & Bil": "💡 Utiliti & Bil",
    "Pengangkutan": "🚗 Pengangkutan",
    "Hiburan": "🎬 Hiburan",
    "Kesihatan": "💊 Kesihatan",
    "Beli-belah": "🛍️ Beli-belah",
    "Lain-lain": "📦 Lain-lain"
}

def format_kategori_ikon(kat):
    kat_str = str(kat)
    for k, v in IKON_KATEGORI.items():
        if k in kat_str:
            return v
    return kat_str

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
            st.error("⚠️ Pelayan sibuk. Sila tunggu 30 saat.")
        else:
            st.error(f"Ralat: {e}")
        return False

# Muat semua data
df_all_records = load_data("Perbelanjaan", ["Tarikh", "Kategori", "Jumlah (RM)", "Nota"])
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

# Pisahkan rekod Pendapatan dan Perbelanjaan secara automatik
if not df_all_records.empty:
    df_all_records["Kategori_Str"] = df_all_records["Kategori"].astype(str)
    mask_income = df_all_records["Kategori_Str"].str.startswith("💵 Pendapatan")
    df_income = df_all_records[mask_income].drop(columns=["Kategori_Str"]).copy()
    df_expenses = df_all_records[~mask_income].drop(columns=["Kategori_Str"]).copy()
    df_all_records = df_all_records.drop(columns=["Kategori_Str"])
else:
    df_income = pd.DataFrame(columns=["Tarikh", "Kategori", "Jumlah (RM)", "Nota"])
    df_expenses = pd.DataFrame(columns=["Tarikh", "Kategori", "Jumlah (RM)", "Nota"])

# --- TAJUK UTAMA DI TENGAH ---
st.markdown('<div class="header-title">💰 Money Manager</div>', unsafe_allow_html=True)

# --- DASHBOARD UTAMA (GRID 2 KOLUM SEBELAH-MENYEBELAH) ---
total_savings = pd.to_numeric(df_savings["Jumlah Simpanan (RM)"], errors="coerce").fillna(0).sum() if not df_savings.empty else 0.0
total_debts = pd.to_numeric(df_debts["Jumlah Hutang (RM)"], errors="coerce").fillna(0).sum() if not df_debts.empty else 0.0
net_worth = total_savings - total_debts

sekarang = datetime.date.today().strftime("%Y-%m")
belanja_bulan_ini = 0.0
pendapatan_bulan_ini = 0.0

if not df_expenses.empty:
    df_exp_temp = df_expenses.copy()
    df_exp_temp["Jumlah (RM)"] = pd.to_numeric(df_exp_temp["Jumlah (RM)"], errors="coerce").fillna(0)
    df_exp_temp["Bulan"] = pd.to_datetime(df_exp_temp["Tarikh"], errors="coerce").dt.to_period("M").astype(str)
    belanja_bulan_ini = df_exp_temp[df_exp_temp["Bulan"] == sekarang]["Jumlah (RM)"].sum()

if not df_income.empty:
    df_inc_temp = df_income.copy()
    df_inc_temp["Jumlah (RM)"] = pd.to_numeric(df_inc_temp["Jumlah (RM)"], errors="coerce").fillna(0)
    df_inc_temp["Bulan"] = pd.to_datetime(df_inc_temp["Tarikh"], errors="coerce").dt.to_period("M").astype(str)
    pendapatan_bulan_ini = df_inc_temp[df_inc_temp["Bulan"] == sekarang]["Jumlah (RM)"].sum()

aliran_tunai_bersih = pendapatan_bulan_ini - belanja_bulan_ini

# Grid Berdua Sebelah-menyebelahan
col_left, col_right = st.columns(2)

with col_left:
    st.markdown(f'<div class="metric-container"><div class="metric-label">🏦 Simpanan</div><div class="metric-value">RM {total_savings:,.2f}</div></div>', unsafe_allow_html=True)
with col_right:
    st.markdown(f'<div class="metric-container"><div class="metric-label">📉 Hutang</div><div class="metric-value">RM {total_debts:,.2f}</div></div>', unsafe_allow_html=True)

with col_left:
    color_nw = "#23c14a" if net_worth >= 0 else "#ff4b4b"
    st.markdown(f'<div class="metric-container"><div class="metric-label">⚖️ Net Worth</div><div class="metric-value" style="color: {color_nw};">RM {net_worth:,.2f}</div></div>', unsafe_allow_html=True)
with col_right:
    st.markdown(f'<div class="metric-container"><div class="metric-label">💵 Pendapatan ({sekarang})</div><div class="metric-value" style="color: #4da6ff;">RM {pendapatan_bulan_ini:,.2f}</div></div>', unsafe_allow_html=True)

with col_left:
    st.markdown(f'<div class="metric-container"><div class="metric-label">💸 Belanja ({sekarang})</div><div class="metric-value" style="color: #ffa64d;">RM {belanja_bulan_ini:,.2f}</div></div>', unsafe_allow_html=True)
with col_right:
    color_cf = "#23c14a" if aliran_tunai_bersih >= 0 else "#ff4b4b"
    st.markdown(f'<div class="metric-container"><div class="metric-label">📊 Cashflow Bersih</div><div class="metric-value" style="color: {color_cf};">RM {aliran_tunai_bersih:,.2f}</div></div>', unsafe_allow_html=True)

# --- STATUS BAJET BULANAN ---
peratus_bajet = (belanja_bulan_ini / had_bajet_semasa) * 100 if had_bajet_semasa > 0 else 0
baki_bajet = had_bajet_semasa - belanja_bulan_ini

if peratus_bajet >= 100:
    st.error(f"🚨 Melebihi Bajet: {peratus_bajet:.1f}% (Terlebih: RM {abs(baki_bajet):,.2f})")
elif peratus_bajet >= 80:
    st.warning(f"⚠️ Hampir Had: {peratus_bajet:.1f}% (Baki: RM {baki_bajet:,.2f})")
else:
    st.success(f"✅ Bajet Selamat (Baki: RM {baki_bajet:,.2f})")
st.progress(min(peratus_bajet / 100.0, 1.0))

# --- SIDEBAR: TAMBAH & KEMAS KINI ---
st.sidebar.header(" Menu")
menu = st.sidebar.selectbox("Option", [
    "Tambah Perbelanjaan", "Tambah Pendapatan", "Urus Simpanan", "Urus Hutang", "Urus Matlamat Simpanan", "Tetapkan Had Bajet"
])

if menu == "Tambah Perbelanjaan":
    tarikh = st.sidebar.date_input("Tarikh", datetime.date.today())
    kategori_pilihan = st.sidebar.selectbox("Kategori", list(IKON_KATEGORI.values()))
    jumlah = st.sidebar.number_input("Jumlah (RM)", min_value=0.01, step=1.0, format="%.2f")
    nota = st.sidebar.text_input("Nota / Catatan", placeholder="cth: Makan tengah hari")
    
    if st.sidebar.button("💾 Simpan Perbelanjaan", use_container_width=True):
        new_row = pd.DataFrame([{"Tarikh": str(tarikh), "Kategori": kategori_pilihan, "Jumlah (RM)": jumlah, "Nota": nota}])
        df_all_records = pd.concat([df_all_records, new_row], ignore_index=True)
        if save_data(df_all_records, "Perbelanjaan"):
            st.sidebar.success("Berjaya disimpan!")
            time.sleep(1)
            st.rerun()

elif menu == "Tambah Pendapatan":
    tarikh_inc = st.sidebar.date_input("Tarikh", datetime.date.today())
    sumber_inc = st.sidebar.selectbox("Sumber Pendapatan", ["💵 Pendapatan: Gaji", "💵 Pendapatan: Side Income", "💵 Pendapatan: Bonus / Dividen", "💵 Pendapatan: Lain-lain"])
    jumlah_inc = st.sidebar.number_input("Jumlah Pendapatan (RM)", min_value=0.01, step=10.0, format="%.2f")
    nota_inc = st.sidebar.text_input("Nota", placeholder="cth: Gaji bulanan")
    
    if st.sidebar.button("💾 Simpan Pendapatan", use_container_width=True):
        new_row = pd.DataFrame([{"Tarikh": str(tarikh_inc), "Kategori": sumber_inc, "Jumlah (RM)": jumlah_inc, "Nota": nota_inc}])
        df_all_records = pd.concat([df_all_records, new_row], ignore_index=True)
        if save_data(df_all_records, "Perbelanjaan"):
            st.sidebar.success("Pendapatan direkodkan!")
            time.sleep(1)
            st.rerun()

elif menu == "Urus Simpanan":
    senarai_platform = ["+ Tambah Platform Baharu"] + (df_savings["Platform"].dropna().unique().tolist() if not df_savings.empty else [])
    pilihan_p = st.sidebar.selectbox("Pilih Platform", senarai_platform)
    
    if pilihan_p == "+ Tambah Platform Baharu":
        platform = st.sidebar.text_input("Nama Platform Baharu").strip()
        nilai_asal = 0.0
    else:
        platform = pilihan_p
        nilai_asal = float(pd.to_numeric(df_savings.loc[df_savings["Platform"] == platform, "Jumlah Simpanan (RM)"].values[0], errors="coerce") or 0.0)
        
    jumlah_simpanan = st.sidebar.number_input("Jumlah Simpanan Semasa (RM)", min_value=0.0, value=nilai_asal, step=10.0, format="%.2f")
    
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

elif menu == "Urus Hutang":
    senarai_hutang = ["+ Tambah Hutang Baharu"] + (df_debts["Nama Hutang"].dropna().unique().tolist() if not df_debts.empty else [])
    pilihan_h = st.sidebar.selectbox("Pilih Hutang", senarai_hutang)
    
    if pilihan_h == "+ Tambah Hutang Baharu":
        nama_hutang = st.sidebar.text_input("Nama Hutang Baharu").strip()
        baki_asal = 0.0
    else:
        nama_hutang = pilihan_h
        baki_asal = float(pd.to_numeric(df_debts.loc[df_debts["Nama Hutang"] == nama_hutang, "Jumlah Hutang (RM)"].values[0], errors="coerce") or 0.0)
        
    jumlah_hutang = st.sidebar.number_input("Baki Hutang Semasa (RM)", min_value=0.0, value=baki_asal, step=10.0, format="%.2f")
    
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

elif menu == "Urus Matlamat Simpanan":
    senarai_matlamat = ["+ Tambah Matlamat Baharu"] + (df_goals["Nama Matlamat"].dropna().unique().tolist() if not df_goals.empty else [])
    pilihan_m = st.sidebar.selectbox("Pilih Matlamat", senarai_matlamat)
    
    if pilihan_m == "+ Tambah Matlamat Baharu":
        nama_matlamat = st.sidebar.text_input("Nama Matlamat Baharu").strip()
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
            
    if pilihan_m != "+ Tambah Matlamat Baharu":
        if st.sidebar.button("🗑️ Padam Matlamat Ini", type="primary", use_container_width=True):
            df_goals = df_goals[df_goals["Nama Matlamat"] != nama_matlamat]
            if save_data(df_goals, "Matlamat"):
                st.sidebar.success("Dipadam!")
                time.sleep(1)
                st.rerun()

elif menu == "Tetapkan Had Bajet":
    had_baru = st.sidebar.number_input("Had Sebulan (RM)", min_value=10.0, value=had_bajet_semasa, step=50.0)
    if st.sidebar.button("💾 Simpan Had Bajet", use_container_width=True):
        if save_data(pd.DataFrame([{"Had Bajet (RM)": had_baru}]), "Bajet"):
            st.sidebar.success("Bajet dikemas kini!")
            time.sleep(1)
            st.rerun()

# --- TAB UTAMA ---
tab1, tab2, tab3, tab4 = st.tabs(["📝 Transaksi", "📈 Analisis & Trend", "🎯 Matlamat", "🏦 Aset & Liabiliti"])

with tab1:
    st.subheader("Rekod Transaksi")
    if not df_all_records.empty:
        df_all_records["Kategori"] = df_all_records["Kategori"].apply(format_kategori_ikon)

    edited_records = st.data_editor(
        df_all_records, 
        num_rows="dynamic", 
        use_container_width=True, 
        hide_index=True,
        key="editor_transaksi"
    )
    if st.button("💾 Simpan Perubahan", use_container_width=True):
        if save_data(edited_records.dropna(how="all"), "Perbelanjaan"):
            st.success("Rekod telah dikemas kini!")
            time.sleep(1)
            st.rerun()

with tab2:
    if not df_expenses.empty and "Tarikh" in df_expenses.columns:
        df_exp_an = df_expenses.copy()
        df_exp_an["Kategori"] = df_exp_an["Kategori"].apply(format_kategori_ikon)
        df_exp_an["Jumlah (RM)"] = pd.to_numeric(df_exp_an["Jumlah (RM)"], errors="coerce").fillna(0)
        df_exp_an["Bulan"] = pd.to_datetime(df_exp_an["Tarikh"], errors="coerce").dt.to_period("M").astype(str)
        bulan_list = sorted(df_exp_an["Bulan"].dropna().unique(), reverse=True)
        
        if len(bulan_list) > 0:
            pilihan_bulan = st.selectbox("Pilih Bulan", bulan_list)
            df_filtered = df_exp_an[df_exp_an["Bulan"] == pilihan_bulan]
            jumlah_bulan_pilihan = df_filtered["Jumlah (RM)"].sum()
            
            st.markdown(f"**Jumlah Perbelanjaan ({pilihan_bulan}): RM {jumlah_bulan_pilihan:,.2f}**")
            cat_sum = df_filtered.groupby("Kategori")["Jumlah (RM)"].sum().reset_index().sort_values(by="Jumlah (RM)", ascending=False)
            
            c_chart, c_table = st.columns([1.2, 1])
            with c_chart:
                if not cat_sum.empty and cat_sum["Jumlah (RM)"].sum() > 0:
                    fig, ax = plt.subplots(figsize=(5, 3.8))
                    clean_labels = [k.split(" ", 1)[-1] if " " in k else k for k in cat_sum["Kategori"]]
                    ax.pie(cat_sum["Jumlah (RM)"], labels=clean_labels, autopct="%1.1f%%", startangle=140, colors=plt.cm.Set3.colors)
                    ax.axis("equal")
                    st.pyplot(fig)
            with c_table:
                st.dataframe(cat_sum, hide_index=True, use_container_width=True)
            
            st.divider()
            st.markdown("#### 📈 Trend Aliran Perbelanjaan Bulanan")
            monthly_trend = df_exp_an.groupby("Bulan")["Jumlah (RM)"].sum().reset_index().sort_values(by="Bulan")
            
            fig2, ax2 = plt.subplots(figsize=(7, 3))
            ax2.plot(monthly_trend["Bulan"], monthly_trend["Jumlah (RM)"], marker="o", color="#4da6ff", linewidth=2.5)
            ax2.fill_between(monthly_trend["Bulan"], monthly_trend["Jumlah (RM)"], color="#4da6ff", alpha=0.15)
            ax2.set_ylabel("RM")
            ax2.grid(True, linestyle="--", alpha=0.4)
            st.pyplot(fig2)
        else:
            st.info("Tiada rekod tarikh yang sah.")
    else:
        st.info("Sila masukkan data perbelanjaan terlebih dahulu.")

with tab3:
    st.subheader("Tabung Matlamat")
    if not df_goals.empty:
        for _, row in df_goals.iterrows():
            nama_m = row.get("Nama Matlamat", "Matlamat")
            curr = float(pd.to_numeric(row.get("Semasa (RM)", 0), errors="coerce") or 0.0)
            target = float(pd.to_numeric(row.get("Sasaran (RM)", 1), errors="coerce") or 1.0)
            target = max(target, 1.0)
            pct = (curr / target) * 100
            
            status_emoji = "🎉 (TERCAPAI!)" if pct >= 100 else f"({pct:.1f}%)"
            st.write(f"**{nama_m}**: RM {curr:,.2f} / RM {target:,.2f} **{status_emoji}**")
            st.progress(min(curr / target, 1.0))
    else:
        st.info("Tiada matlamat simpanan lagi.")

with tab4:
    c1, c2 = st.columns(2)
    with c1:
        st.write("**🏦 Simpanan**")
        st.dataframe(df_savings, hide_index=True, use_container_width=True)
    with c2:
        st.write("**📉 Hutang**")
        st.dataframe(df_debts, hide_index=True, use_container_width=True)
