"""External service layer for Google Sheets, Google Drive, and image preparation."""

from __future__ import annotations

import base64
import datetime
import logging
import re
import time
from io import BytesIO
from typing import List, Optional, Tuple

import pandas as pd
import requests
import streamlit as st
from streamlit_gsheets import GSheetsConnection

try:
    from PIL import Image, ImageOps
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

logger = logging.getLogger(__name__)

MAX_UPLOAD_MB = 20


def get_gsheets_connection() -> GSheetsConnection:
    """Return the configured Streamlit Google Sheets connection."""
    return st.connection("gsheets", type=GSheetsConnection)


@st.cache_data(ttl=60, show_spinner=False)
def load_worksheet(
    _conn: GSheetsConnection, worksheet_name: str, columns: List[str]
) -> pd.DataFrame:
    """Read a Google Sheets worksheet with retry handling for rate limits."""
    for attempt in range(3):
        try:
            df = _conn.read(worksheet=worksheet_name, ttl="60s")
            if df is None or df.empty or len(df.columns) == 0:
                return pd.DataFrame(columns=columns)
            df = df.dropna(how="all")
            for col in columns:
                if col not in df.columns:
                    df[col] = None
            return df[columns]
        except Exception as exc:
            err_text = str(exc)
            logger.warning("Worksheet load failed (%s, attempt %d): %s", worksheet_name, attempt + 1, err_text)
            if "429" in err_text or "RESOURCE_EXHAUSTED" in err_text:
                time.sleep(2)
                continue
            return pd.DataFrame(columns=columns)
    return pd.DataFrame(columns=columns)


def save_worksheet(
    conn: GSheetsConnection, df: pd.DataFrame, worksheet_name: str
) -> Tuple[bool, Optional[str]]:
    """Persist a DataFrame to Google Sheets and clear cached reads."""
    try:
        conn.update(worksheet=worksheet_name, data=df)
        st.cache_data.clear()
        return True, None
    except Exception as exc:
        err_text = str(exc)
        logger.error("Worksheet save failed (%s): %s", worksheet_name, err_text)
        if "429" in err_text or "RESOURCE_EXHAUSTED" in err_text:
            return False, "Google Sheets is temporarily busy (rate limit). Please wait 30 seconds and try again."
        if worksheet_name == "Settings":
            return (
                False,
                "Could not save Settings. Verify that a tab named 'Settings' exists with headers 'Background URL' and 'Overlay'.",
            )
        return False, "Could not save changes to Google Sheets. Please try again."


def prepare_image_bytes(
    uploaded_file,
    max_dim: int = 1600,
    quality: int = 82,
    compress: bool = True,
) -> Tuple[Optional[bytes], Optional[str], Optional[str]]:
    """Validate and optionally resize an uploaded image while preserving orientation."""
    raw_bytes = uploaded_file.getvalue()
    size_mb = len(raw_bytes) / (1024 * 1024)
    if size_mb > MAX_UPLOAD_MB:
        return None, None, f"File is too large ({size_mb:.1f} MB). Maximum allowed size is {MAX_UPLOAD_MB} MB."

    mime_type = uploaded_file.type or "image/jpeg"
    if not compress or not PIL_AVAILABLE:
        return raw_bytes, mime_type, None

    try:
        img = Image.open(BytesIO(raw_bytes))
        img = ImageOps.exif_transpose(img).convert("RGB")
        img.thumbnail((max_dim, max_dim), Image.LANCZOS)
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        return buf.getvalue(), "image/jpeg", None
    except Exception as exc:
        logger.error("Image processing failed: %s", exc)
        return None, None, "Could not read the selected image file. Please try a JPG or PNG photo."


def upload_bytes_to_drive(
    file_bytes: bytes, mime_type: str = "image/jpeg", prefix: str = "receipt"
) -> Tuple[str, Optional[str]]:
    """Upload image bytes to Google Drive via the configured Apps Script Web App."""
    upload_url = st.secrets.get("drive_upload_url")
    if not upload_url:
        return "", "Google Drive upload URL is not configured in Streamlit Secrets."

    try:
        b64_image = base64.b64encode(file_bytes).decode("utf-8")
        ext = "png" if "png" in mime_type else "jpg"
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        payload = {
            "image": b64_image,
            "mimeType": mime_type,
            "filename": f"{prefix}_{timestamp}.{ext}",
        }
        response = requests.post(upload_url, json=payload, timeout=45)
        if response.status_code != 200:
            logger.error("Drive upload HTTP %d", response.status_code)
            return "", f"Upload failed (HTTP {response.status_code}). Check your Google Apps Script permissions."

        try:
            res_data = response.json()
        except ValueError:
            return "", "Upload failed: unexpected response from Google Apps Script."

        if res_data.get("status") == "success":
            return str(res_data.get("url", "")), None
        return "", f"Google Drive rejected the upload: {res_data.get('message', 'Unknown error')}"
    except requests.Timeout:
        return "", "Upload timed out. Try a smaller photo or use a direct Google Drive link."
    except Exception as exc:
        logger.error("Drive upload exception: %s", exc)
        return "", "Network error while uploading image. Please try again."


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_image_as_data_uri(url: str) -> str:
    """Convert a Google Drive share link into a browser-safe data URI."""
    clean_url = (url or "").strip()
    if not clean_url:
        return ""

    if "drive.google.com" in clean_url:
        match = re.search(r"(?:/d/|id=)([a-zA-Z0-9_-]+)", clean_url)
        if not match:
            return ""
        direct_url = f"https://drive.google.com/uc?export=download&id={match.group(1)}"
        try:
            resp = requests.get(direct_url, timeout=15)
            content_type = resp.headers.get("Content-Type", "")
            if resp.status_code == 200 and "image" in content_type:
                b64 = base64.b64encode(resp.content).decode("utf-8")
                return f"data:{content_type};base64,{b64}"
        except Exception as exc:
            logger.warning("Failed to fetch background image from Drive: %s", exc)
            return ""
        return ""

    if clean_url.startswith(("https://", "http://", "data:image/")):
        return clean_url
    return ""
