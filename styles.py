"""Cohesive design system styles and safe HTML UI helpers."""

from __future__ import annotations

import html
import streamlit as st

COLORS = {
    "positive": "#10b981",
    "negative": "#ef4444",
    "income": "#38bdf8",
    "expense": "#f59e0b",
    "neutral": "#f8fafc",
    "accent": "#ef4444",
}


def inject_base_styles() -> None:
    """Inject the application's core design system CSS."""
    css = """
    <style>
    :root {
        --surface-dark: rgba(15, 23, 42, 0.88);
        --surface-card: rgba(15, 23, 42, 0.86);
        --border-subtle: rgba(148, 163, 184, 0.22);
        --text-primary: #f8fafc;
        --text-muted: #94a3b8;
        --accent-red: #ef4444;
    }

    html, body, [class*="css"] {
        font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }

    /* Hide non-essential Streamlit chrome while preserving the sidebar toggle (>>) */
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

    /* High-contrast sidebar toggle button (>>) */
    [data-testid='stExpandSidebarButton'] button,
    [data-testid='collapsedControl'] button,
    [data-testid='stSidebarCollapsedControl'] button {
        background-color: var(--surface-dark) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: 10px !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.4) !important;
    }
    [data-testid='stExpandSidebarButton'] svg,
    [data-testid='collapsedControl'] svg,
    [data-testid='stSidebarCollapsedControl'] svg {
        fill: var(--text-primary) !important;
        color: var(--text-primary) !important;
    }

    /* Main container spacing */
    .stApp, [data-testid='stAppViewContainer'], section.main {
        padding-top: 0px !important;
        margin-top: 0px !important;
    }
    [data-testid='stAppViewBlockContainer'],
    [data-testid='stMainBlockContainer'],
    .stMainBlockContainer,
    .main .block-container,
    .block-container {
        padding-top: 2.5rem !important;
        padding-bottom: 48px !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
        max-width: 1120px !important;
    }

    /* Login screen */
    .login-card {
        max-width: 400px;
        margin: 12vh auto 1rem auto;
        padding: 28px 24px;
        text-align: center;
        background: var(--surface-card);
        border: 1px solid var(--border-subtle);
        border-radius: 14px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
    }
    .login-title {
        font-size: 26px !important;
        font-weight: 700 !important;
        color: var(--text-primary);
        margin-bottom: 6px;
    }
    .login-subtitle {
        font-size: 14px !important;
        color: var(--text-muted);
    }

    /* Page header badge */
    .header-wrap {
        display: flex;
        justify-content: center;
        margin-bottom: 14px;
    }
    .header-badge {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: var(--surface-dark);
        border: 1px solid var(--border-subtle);
        border-radius: 12px;
        padding: 8px 20px;
        font-size: 21px;
        font-weight: 700;
        letter-spacing: 0.3px;
        color: var(--text-primary);
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.4);
    }

    /* KPI metric cards */
    .kpi-card {
        background: var(--surface-card);
        border: 1px solid var(--border-subtle);
        border-radius: 12px;
        padding: 12px 14px;
        margin-bottom: 8px;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.35);
    }
    .kpi-label {
        font-size: 11px;
        font-weight: 600;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 0.6px;
    }
    .kpi-value {
        font-size: 18px;
        font-weight: 700;
        margin-top: 4px;
        color: var(--text-primary);
    }

    /* Section surface container for readability over custom backgrounds */
    .section-banner {
        background: var(--surface-dark);
        border: 1px solid var(--border-subtle);
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 10px;
        color: var(--text-primary);
        font-weight: 600;
        font-size: 15px;
    }

    /* Primary 5-tab navigation bar */
    div[data-testid='stTabs'] div[role="tablist"] {
        display: flex !important;
        justify-content: space-between !important;
        align-items: center !important;
        width: 100% !important;
        background: var(--surface-dark) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: 12px !important;
        padding: 6px !important;
        gap: 6px !important;
        margin-bottom: 14px !important;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.45) !important;
    }
    div[data-testid='stTabs'] button[data-baseweb="tab"] {
        flex: 1 1 0 !important;
        justify-content: center !important;
        align-items: center !important;
        height: 40px !important;
        padding: 4px 6px !important;
        margin: 0 !important;
        border-radius: 8px !important;
        background-color: rgba(255, 255, 255, 0.04) !important;
        border: 1px solid rgba(148, 163, 184, 0.16) !important;
        transition: background-color 0.15s ease, border-color 0.15s ease !important;
    }
    div[data-testid='stTabs'] button[data-baseweb="tab"] p,
    div[data-testid='stTabs'] button[data-baseweb="tab"] * {
        font-size: 13px !important;
        font-weight: 600 !important;
        color: #cbd5e1 !important;
        white-space: nowrap !important;
    }
    div[data-testid='stTabs'] button[data-baseweb="tab"][aria-selected="true"] {
        background-color: var(--accent-red) !important;
        border-color: #f87171 !important;
        box-shadow: 0 2px 8px rgba(239, 68, 68, 0.35) !important;
    }
    div[data-testid='stTabs'] button[data-baseweb="tab"][aria-selected="true"] p,
    div[data-testid='stTabs'] button[data-baseweb="tab"][aria-selected="true"] * {
        color: #ffffff !important;
        font-weight: 700 !important;
    }
    div[data-testid='stTabs'] div[data-baseweb='tab-highlight'],
    div[data-testid='stTabs'] div[data-baseweb='tab-border'] {
        display: none !important;
    }
    div[data-testid='stTabs'] div[data-baseweb='tab-panel'] {
        width: 100% !important;
    }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def apply_custom_background(bg_source: str, overlay_alpha: float = 0.65) -> None:
    """Apply a user-configured background image with a readability darkness overlay."""
    if not bg_source:
        return
    alpha = max(0.0, min(0.95, float(overlay_alpha)))
    safe_src = bg_source.replace('"', "").replace("'", "")
    bg_css = f"""
    <style>
    .stApp {{
        background-image: linear-gradient(rgba(2, 6, 23, {alpha}), rgba(2, 6, 23, {alpha})), url("{safe_src}");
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


def render_kpi_card(label: str, value: str, value_color: str = COLORS["neutral"]) -> None:
    """Render an escaped, high-contrast KPI metric card."""
    safe_label = html.escape(label)
    safe_value = html.escape(value)
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{safe_label}</div>
            <div class="kpi-value" style="color: {value_color};">{safe_value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
