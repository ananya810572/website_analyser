"""
utils.py — Shared helpers for Website Performance Analyzer.

Contains:
  - Authentication helpers (bcrypt-based)
  - PageSpeed Insights API helpers (retry + caching)
  - Chart/score helpers shared across pages
"""

import re
import time
import os

import bcrypt
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ── Authentication ─────────────────────────────────────────────────────────────

def verify_password(plain: str, hashed: str) -> bool:
    """Return True if plain-text password matches the stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except Exception:
        return False


def authenticate(email: str, password: str) -> bool:
    """
    Look up the email in st.secrets["credentials"] and verify the password.
    Returns True on success, False otherwise.
    """
    creds = st.secrets.get("credentials", {})
    stored_hash = creds.get(email.strip().lower())
    if not stored_hash:
        return False
    return verify_password(password, stored_hash)


# ── URL validation ─────────────────────────────────────────────────────────────

_URL_PATTERN = re.compile(
    r'^(https?://)'
    r'([a-zA-Z0-9.-]+)'
    r'(\.[a-zA-Z]{2,})'
    r'(:\d+)?'
    r'(/[^\s]*)?$'
)

def is_valid_url(url: str) -> bool:
    """Return True only for well-formed http/https URLs."""
    return bool(_URL_PATTERN.match(url.strip()))


# ── PageSpeed Insights API ─────────────────────────────────────────────────────

_PAGESPEED_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
_MAX_RETRIES        = 3
_BACKOFF_BASE       = 2   # wait = base ** (attempt+1) → 2 s, 4 s, 8 s


def fetch_pagespeed(url: str, strategy: str, api_key: str) -> dict:
    """
    Call Google PageSpeed Insights API v5 with exponential backoff on 429/5xx.
    Raises:
        ValueError       – bad URL (HTTP 400)
        PermissionError  – invalid/missing key (HTTP 403)
        RuntimeError     – quota exhausted after all retries (HTTP 429)
        ConnectionError  – network or unexpected HTTP error
        requests.exceptions.Timeout
    """
    params = {"url": url, "strategy": strategy, "category": "performance"}
    if api_key:
        params["key"] = api_key

    last_exc: Exception | None = None

    for attempt in range(_MAX_RETRIES):
        try:
            resp = requests.get(_PAGESPEED_ENDPOINT, params=params, timeout=30)
        except requests.exceptions.Timeout:
            raise
        except requests.exceptions.ConnectionError as exc:
            raise ConnectionError(
                "Could not reach the PageSpeed API. "
                "Check your internet connection and try again."
            ) from exc

        if resp.status_code in (400, 403):
            # Google returns 400 for both bad URLs AND invalid API keys.
            # Inspect the actual error body to tell them apart.
            try:
                google_msg = resp.json().get("error", {}).get("message", "")
                google_status = resp.json().get("error", {}).get("status", "")
            except Exception:
                google_msg = ""
                google_status = ""

            # "API key not valid" and "API_KEY_INVALID" both appear in key errors
            key_problem = (
                "key" in google_msg.lower()
                or "API_KEY" in google_status
                or resp.status_code == 403
            )
            if key_problem:
                raise PermissionError(
                    "The API key is invalid or has not been activated for the "
                    "PageSpeed Insights API.\n"
                    f"Google says: {google_msg}\n"
                    "Fix: open .streamlit/secrets.toml and replace PAGESPEED_API_KEY "
                    "with a valid key from "
                    "https://developers.google.com/speed/docs/insights/v5/get-started"
                )
            raise ValueError(
                "The URL could not be analysed. "
                "Make sure the website is publicly accessible and the URL is correct.\n"
                f"Google says: {google_msg}"
            )

        if resp.status_code in (429, 500, 503):
            wait = _BACKOFF_BASE ** (attempt + 1)
            if attempt < _MAX_RETRIES - 1:
                time.sleep(wait)
                last_exc = ConnectionError(f"HTTP {resp.status_code}, retrying…")
                continue
            if resp.status_code == 429:
                raise RuntimeError(
                    "API quota exhausted. The rate limit has been reached.\n"
                    "Solutions:\n"
                    "• Wait a few minutes and try again.\n"
                    "• Add a free API key to .streamlit/secrets.toml "
                    "(PAGESPEED_API_KEY) for a higher quota.\n"
                    "• Get a key at: https://developers.google.com/speed/docs/insights/v5/get-started"
                )
            raise ConnectionError(
                f"PageSpeed API returned HTTP {resp.status_code} after "
                f"{_MAX_RETRIES} attempts. Please try again later."
            )

        if resp.status_code != 200:
            raise ConnectionError(
                f"PageSpeed API returned HTTP {resp.status_code}. Please try again later."
            )

        # Success — parse Lighthouse JSON
        data   = resp.json()
        cats   = data.get("lighthouseResult", {}).get("categories", {})
        audits = data.get("lighthouseResult", {}).get("audits", {})

        def _ms(aid):
            raw = audits.get(aid, {}).get("numericValue")
            return round(raw, 1) if raw is not None else None

        def _disp(aid):
            return audits.get(aid, {}).get("displayValue", "N/A")

        def _sc(aid):
            raw = audits.get(aid, {}).get("score")
            return round(raw * 100, 1) if raw is not None else None

        perf = cats.get("performance", {}).get("score")
        perf = round(perf * 100) if perf is not None else None

        return {
            "url": url, "strategy": strategy.capitalize(),
            "performance_score":   perf,
            "fcp_ms":              _ms("first-contentful-paint"),
            "fcp_display":         _disp("first-contentful-paint"),
            "lcp_ms":              _ms("largest-contentful-paint"),
            "lcp_display":         _disp("largest-contentful-paint"),
            "speed_index_ms":      _ms("speed-index"),
            "speed_index_display": _disp("speed-index"),
            "tbt_ms":              _ms("total-blocking-time"),
            "tbt_display":         _disp("total-blocking-time"),
            "cls_score":           _sc("cumulative-layout-shift"),
            "cls_display":         _disp("cumulative-layout-shift"),
            "audits":              audits,
        }

    raise last_exc or ConnectionError("Analysis failed after all retries.")


@st.cache_data(ttl=300, show_spinner=False)
def cached_pagespeed(url: str, strategy: str, api_key: str) -> dict:
    """Cached wrapper — same URL+strategy+key reuses result for 5 minutes."""
    return fetch_pagespeed(url, strategy, api_key)


# ── Score helpers ──────────────────────────────────────────────────────────────

def score_color(score) -> str:
    if score is None: return "#7f8c8d"
    if score >= 90:   return "#27ae60"
    if score >= 50:   return "#e67e22"
    return "#c0392b"


def score_label(score) -> str:
    if score is None: return "N/A"
    if score >= 90:   return "Good"
    if score >= 50:   return "Needs Improvement"
    return "Poor"
