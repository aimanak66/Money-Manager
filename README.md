# 💰 Personal Money Manager

A mobile-friendly personal finance web application built with **Python** and **Streamlit**, powered by **Google Sheets** as a real-time cloud database. Designed to make daily budgeting, expense tracking, and net worth monitoring effortless right from a smartphone.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white)
![Google Sheets](https://img.shields.io/badge/Database-Google%20Sheets-34A853?logo=googlesheets&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Charts-Matplotlib-11557C)

<!-- Optional: Replace with a screenshot or GIF of your app -->
<!-- ![App Screenshot](screenshot.png) -->

---

## ✨ Key Features

- **🔐 PIN Security:** Protected login screen backed by `st.secrets` to keep personal financial records private.
- **📊 Home Dashboard:** Displays real-time metric cards (Total Savings, Debts, Net Worth, Monthly Income & Expenses, Net Cash Flow), a monthly budget progress bar, and quick-entry modals (`@st.dialog`).
- **📝 Interactive Transaction History:** Edit or delete past transactions directly in-place using `st.data_editor`.
- **📈 Financial Analytics:** Visualizes category-based spending breakdowns (pie chart) and monthly expense trends (line chart) with `matplotlib`.
- **🎯 Savings Goals (Sinking Funds):** Tracks progress toward specific financial targets with dynamic progress bars.
- **💼 Portfolio Overview:** Consolidates assets (savings across platforms) and liabilities (debts) in one view.
- **⚡ Cloud-Optimized Data Handling:** Syncs across 5 Google Sheets worksheets (*Expenses/Income, Savings, Debts, Goals, Budget*) with caching (`ttl=60`) and graceful HTTP 429 rate-limit handling.

---

## 🛠️ Tech Stack

- **Frontend & Framework:** Streamlit (`@st.dialog`, `st.data_editor`, `st.tabs`)
- **Database:** Google Sheets via `st-gsheets-connection` (`GSheetsConnection`)
- **Data Processing & Visualization:** Pandas, Matplotlib
- **Deployment & Secrets Management:** Streamlit Community Cloud

---

## 🚀 Getting Started (Run Locally)

### 1. Clone the Repository
```bash
git clone https://github.com/aimanak66/aplikasi-Perbelanjaan-.git
cd aplikasi-Perbelanjaan-
```

## 👤 Author
**MUHAMAD AIMAN BIN AHMAD KARSANI**
- LinkedIn: [Muhamad Aiman](https://www.linkedin.com/in/aimankarsani)
- GitHub: [@aimanak66](https://github.com/aimanak66)
