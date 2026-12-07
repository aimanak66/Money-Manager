# 💰 Personal Money Manager

A mobile-friendly personal finance web application built with **Python** and **Streamlit**, powered by **Google Sheets** as a real-time cloud database and **Google Drive** for receipt storage. Designed with a modern glassmorphism UI to make daily budgeting, receipt tracking, and net worth monitoring effortless right from a smartphone.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white)
![Google Sheets](https://img.shields.io/badge/Database-Google%20Sheets-34A853?logo=googlesheets&logoColor=white)
![Google Drive](https://img.shields.io/badge/Storage-Google%20Drive-4285F4?logo=googledrive&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Charts-Matplotlib-11557C)

---

## ✨ Key Features

- **🔐 PIN Security:** Protected login screen backed by `st.secrets` to keep personal financial records private.
- **📸 Receipt Upload to Google Drive:** Attach receipts directly via file upload, HD camera, or mobile Quick Snap—automatically uploaded to Google Drive via Google Apps Script with clickable **🧾 View** links in the History tab.
- **🖼️ Custom Background & Glassmorphism UI:** Personalize the app wallpaper from the sidebar with an adjustable **Darkness Overlay**, automatic image compression (`Pillow`), and translucent glassmorphism cards (`backdrop-filter: blur`) for crisp readability on mobile screens.
- **📊 Home Dashboard:** Real-time metric cards (Total Savings, Debts, Net Worth, Monthly Income & Expenses, Net Cash Flow), monthly budget progress bar, and quick-entry modals (`@st.dialog`).
- **📝 Interactive Transaction History:** Edit or delete past transactions directly in-place using `st.data_editor`, complete with linked receipt views.
- **📈 Financial Analytics:** Category-based spending breakdown (pie chart) and monthly expense trends (line chart) built with `matplotlib` and proper memory management (`plt.close(fig)`).
- **🎯 Savings Goals (Sinking Funds) & Portfolio:** Track progress toward financial targets and view consolidated assets and liabilities in one place.
- **⚡ Cloud-Optimized Data Handling:** Syncs across 6 Google Sheets worksheets (`Expenses`, `Savings`, `Debts`, `Goals`, `Budget`, and `Settings`) with caching (`ttl=60`) and graceful HTTP 429 rate-limit handling.

---

## 🛠️ Tech Stack

- **Frontend & Framework:** Streamlit (`@st.dialog`, `st.data_editor`, `st.tabs`, Custom CSS Glassmorphism)
- **Database & Cloud Storage:** Google Sheets (`st-gsheets-connection`) & Google Drive (via Google Apps Script & `requests`)
- **Data & Image Processing:** Pandas, Matplotlib, Pillow (`PIL`)
- **Deployment & Secrets Management:** Streamlit Community Cloud

---

## 🚀 Getting Started (Run Locally)

### 1. Clone the Repository
```bash
git clone https://github.com/aimanak66/aplikasi-Perbelanjaan-.git
cd aplikasi-Perbelanjaan-
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Secrets
Create a `.streamlit/secrets.toml` file in the root directory (do **not** commit this file to GitHub):

```toml
password = "YOUR_APP_PIN"
drive_upload_url = "YOUR_GOOGLE_APPS_SCRIPT_WEB_APP_URL"

[connections.gsheets]
spreadsheet = "YOUR_GOOGLE_SHEET_URL"
type = "service_account"
# Add your Google Service Account credentials here
```

> **Note:** Prepare a Google Sheet with 6 worksheets: **Expenses**, **Savings**, **Debts**, **Goals**, **Budget**, and **Settings**.

### 4. Run the App
```bash
streamlit run app.py
```

---

## 🔮 Future Improvements
- Multi-user authentication with isolated personal datasets
- Automated recurring expense entries
- Export monthly financial summaries to PDF/CSV

---

## 👤 Author
**MUHAMAD AIMAN BIN AHMAD KARSANI**
- LinkedIn: [Muhamad Aiman](https://www.linkedin.com/in/aimankarsani)
- GitHub: [@aimanak66](https://github.com/aimanak66)
