# 💰 Money Manager

A mobile-friendly personal finance dashboard built with **Streamlit**, **Google Sheets**, **Google Drive**, and **Plotly**. Designed for fast daily expense tracking, receipt archiving, budgeting, and financial analytics from both smartphones and desktops.

---

## ✨ Key Features

- **🔒 PIN Security:** Protected by a PIN stored in Streamlit Secrets (`hmac.compare_digest`) with a one-click **Lock App** button in the sidebar.
- **🏠 Home Dashboard:** Real-time KPI cards for **Total Savings**, **Total Debt**, **Net Worth**, **Monthly Income & Expenses**, **Net Cashflow**, **Monthly Budget Progress**, **Daily Safe-to-Spend**, and **Recent Activity (Last 5)**.
- **📸 HD Receipt Archiving (Google Drive):** Attach receipts via phone HD camera, gallery upload, or quick snap. Images are stored in Google Drive via Google Apps Script and linked directly in the History table.
- **📝 Transaction History & Export:** Filter records by **Month**, **Type**, **Category**, or **Keyword**, export filtered results to **CSV**, and safely edit or delete rows in a dedicated **Edit Records** tab.
- **📊 Interactive Analytics (5 Charts):** Smartphone-optimized dark-theme Plotly charts (`fixedrange` enabled):
  1. **Category Breakdown** (Donut chart + percentage table)
  2. **Monthly Income vs Expenses** (Grouped bar chart with RM labels)
  3. **Budget Pace (Cumulative)** (Daily cumulative spend vs monthly budget limit)
  4. **Spending by Day of Week** (Mon–Sun bar chart highlighting peak spend day)
  5. **This Month vs Last Month** (Horizontal category comparison)
- **🎯 Savings Goals & 🏦 Portfolio:** Track sinking funds with progress bars, monitor liabilities, and visualize **Savings Allocation** across platforms.
- **🖼️ Custom Background:** Personalize the app with your own photo (uploaded to Google Drive or pasted via Google Drive link) and adjust the **Darkness Overlay** slider for readability.

---

## 📁 Project Structure

```text
.
├── app.py                  # Main Streamlit UI, navigation, and interactive charts
├── analytics.py            # Pure business logic for KPIs, filtering, and chart data
├── services.py             # Google Sheets, Google Drive upload, and image helpers
├── styles.py               # Cohesive dark-theme CSS and safe HTML UI components
├── requirements.txt        # Python dependencies
├── test_analytics.py       # Unit tests for core financial calculations
├── .streamlit/
│   └── config.toml         # Upload size and mobile browser settings
└── README.md               # Project documentation
```

---

## 📋 Google Sheets Setup

Create a Google Sheet with **6 tabs** using these exact tab names and Row 1 column headers:

| Worksheet Tab | Row 1 Headers |
|---|---|
| `Expenses` | `Date`, `Category`, `Amount (RM)`, `Note`, `Receipt` |
| `Savings` | `Platform`, `Savings Amount (RM)` |
| `Debts` | `Debt Name`, `Debt Amount (RM)` |
| `Goals` | `Goal Name`, `Target (RM)`, `Current (RM)` |
| `Budget` | `Budget Limit (RM)` |
| `Settings` | `Background URL`, `Overlay` |

---

## ☁️ Google Drive Receipt & Background Upload Setup

1. Create a folder in Google Drive (e.g., `Money Manager Receipts`) and copy its **Folder ID** from the URL.
2. Open [script.google.com](https://script.google.com), create a new project, and deploy a **Web App** (`doPost`) that saves Base64 images to that folder and returns `{ "status": "success", "url": "..." }`.
3. Set deployment permissions to:
   - **Execute as:** `Me`
   - **Who has access:** `Anyone`
4. Copy the generated Web App URL (ending in `/exec`).

---

## 🔐 Streamlit Cloud Secrets Configuration

In your Streamlit Cloud dashboard (**Settings → Secrets**), configure your secrets in TOML format (never commit secrets to GitHub):

```toml
password = "YOUR_SECURITY_PIN"
drive_upload_url = "https://script.google.com/macros/s/YOUR_SCRIPT_ID/exec"

[connections.gsheets]
spreadsheet = "https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/edit"
type = "service_account"
project_id = "your-project-id"
private_key_id = "your-key-id"
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "your-service-account@your-project.iam.gserviceaccount.com"
client_id = "your-client-id"
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "your-cert-url"
```

---

## 🚀 Running Locally & Testing

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the App
```bash
streamlit run app.py
```

### 3. Run Unit Tests
```bash
pip install pytest
pytest test_analytics.py
```

---

## 🛠️ Tech Stack

- **Frontend / Framework:** Streamlit
- **Data Processing:** Pandas
- **Visualizations:** Plotly
- **Storage & Cloud:** Google Sheets (`st-gsheets-connection`), Google Drive (Google Apps Script)
- **Image Handling:** Pillow, Requests
