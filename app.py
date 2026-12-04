"""
Website Performance Analyzer — app.py
Entry point. Manages login, welcome, and dashboard routing via session state.
All existing dashboard and live-analysis functionality is fully preserved.
"""

import os

import bcrypt
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import re
import streamlit as st
import time

from utils import (
    authenticate,
    is_valid_url,
    cached_pagespeed,
    score_color,
    score_label,
)

# ── Page config (must be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="WebPulse | Performance Analytics",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Session state defaults ─────────────────────────────────────────────────────
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
if "user_email" not in st.session_state:
    st.session_state["user_email"] = ""
if "page" not in st.session_state:
    st.session_state["page"] = "login"      # login | welcome | dashboard | live

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Clean font throughout */
html, body, [class*="css"] {
    font-family: "Segoe UI", Arial, sans-serif;
}
/* Blue accent for primary buttons */
div.stButton > button[kind="primary"] {
    background-color: #1a73e8;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 0.5rem 1.5rem;
    font-size: 15px;
    font-weight: 600;
    transition: background 0.2s;
}
div.stButton > button[kind="primary"]:hover {
    background-color: #1558b0;
}
/* Subtle sidebar */
section[data-testid="stSidebar"] {
    background-color: #f8f9fa;
    border-right: 1px solid #e5e7eb;
}
/* Dividers */
hr { border-color: #e5e7eb; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: LOGIN
# ══════════════════════════════════════════════════════════════════════════════

def show_login():
    # Centre the login card on a narrow column
    _, centre, _ = st.columns([1, 1.6, 1])
    with centre:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown(
            """
            <div style="text-align:center;margin-bottom:8px;">
                <span style="font-size:48px;">🌐</span>
            </div>
            <h1 style="text-align:center;font-size:26px;color:#1a73e8;
                       font-family:Segoe UI,Arial,sans-serif;margin-bottom:4px;">
                Website Performance Analyzer
            </h1>
            <p style="text-align:center;color:#57606a;font-size:14px;margin-bottom:28px;">
                Welcome Back! Analyze and Improve Your Website Performance.
            </p>
            """,
            unsafe_allow_html=True,
        )

        with st.form("login_form"):
            email = st.text_input(
                "Email address",
                placeholder="you@example.com",
                autocomplete="email",
            )
            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password",
                autocomplete="current-password",
                help="Demo credentials — email: demo@webpulse.com | password: demo1234",
            )
            submitted = st.form_submit_button(
                "Login",
                use_container_width=True,
                type="primary",
            )

        if submitted:
            if not email.strip() or not password:
                st.error("Please enter both email and password.")
            elif authenticate(email.strip().lower(), password):
                st.session_state["authenticated"] = True
                st.session_state["user_email"]    = email.strip().lower()
                st.session_state["page"]          = "welcome"
                st.rerun()
            else:
                st.error("Invalid email or password. Please try again.")

        st.markdown(
            "<p style='text-align:center;color:#57606a;font-size:12px;margin-top:20px;'>"
            "Demo — email: <b>demo@webpulse.com</b> &nbsp;|&nbsp; password: <b>demo1234</b>"
            "</p>",
            unsafe_allow_html=True,
        )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: WELCOME
# ══════════════════════════════════════════════════════════════════════════════

def show_welcome():
    _sidebar_nav()

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        """
        <div style="text-align:center;">
            <span style="font-size:52px;">🌐</span>
            <h1 style="font-size:32px;color:#1a73e8;
                       font-family:Segoe UI,Arial,sans-serif;margin:8px 0 4px;">
                Website Performance Analyzer
            </h1>
            <p style="color:#57606a;font-size:16px;max-width:620px;
                      margin:0 auto 32px;line-height:1.6;">
                A professional analytics dashboard for monitoring, investigating,
                and improving website performance using real data and live audits.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    # What the app does
    st.subheader("What this application does")
    f1, f2, f3 = st.columns(3)
    with f1:
        st.markdown("#### 📊 Historical Analysis")
        st.markdown(
            "Explore 120 website performance records from an Excel dataset. "
            "View KPI metrics, charts, HTTP error analysis, and smart recommendations."
        )
    with f2:
        st.markdown("#### 🚀 Live Audit")
        st.markdown(
            "Enter any public URL to run a real-time Google Lighthouse audit. "
            "Get Core Web Vitals, a performance score, and actionable recommendations."
        )
    with f3:
        st.markdown("#### 💡 Smart Insights")
        st.markdown(
            "Rule-based recommendations highlight slow loading, high error rates, "
            "poor uptime, and other performance issues detected in the data."
        )

    st.divider()
    st.subheader("Choose an analysis mode")

    opt_a, opt_b = st.columns(2)

    with opt_a:
        st.markdown(
            """
            <div style="border:1px solid #e5e7eb;border-radius:10px;
                        padding:24px;background:#f8f9fa;min-height:120px;">
                <h4 style="color:#1a73e8;margin:0 0 8px;">📂 Historical Dataset Analysis</h4>
                <p style="color:#57606a;font-size:13px;margin:0;">
                    Analyse the uploaded Excel dataset — performance trends,
                    HTTP error distribution, website health ranking, and more.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Open Dataset Dashboard", key="btn_dataset",
                     use_container_width=True, type="primary"):
            st.session_state["page"] = "dashboard"
            st.rerun()

    with opt_b:
        st.markdown(
            """
            <div style="border:1px solid #e5e7eb;border-radius:10px;
                        padding:24px;background:#f8f9fa;min-height:120px;">
                <h4 style="color:#1a73e8;margin:0 0 8px;">🔍 Live Website Analysis</h4>
                <p style="color:#57606a;font-size:13px;margin:0;">
                    Enter a URL and run a live Lighthouse audit powered by
                    Google PageSpeed Insights API. Get Core Web Vitals instantly.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Run Live Analysis", key="btn_live",
                     use_container_width=True, type="primary"):
            st.session_state["page"] = "live"
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR NAVIGATION
# ══════════════════════════════════════════════════════════════════════════════

def _sidebar_nav():
    with st.sidebar:
        st.markdown(
            "<div style='text-align:center;padding:12px 0 4px;'>"
            "<span style='font-size:32px;'>🌐</span><br>"
            "<span style='font-size:14px;font-weight:600;color:#1a73e8;'>"
            "WebPulse</span></div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<p style='text-align:center;font-size:12px;color:#57606a;'>"
            f"{st.session_state.get('user_email','')}</p>",
            unsafe_allow_html=True,
        )
        st.divider()

        nav_items = [
            ("🏠  Welcome",                 "welcome"),
            ("📊  Dataset Dashboard",       "dashboard"),
            ("📐  Statistical Analysis",    "stats"),
            ("🚀  Live Website Analysis",   "live"),
        ]
        for label, page_key in nav_items:
            is_active = st.session_state["page"] == page_key
            if st.button(
                label,
                key=f"nav_{page_key}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state["page"] = page_key
                st.rerun()

        st.divider()
        if st.button("🔒  Logout", key="nav_logout", use_container_width=True):
            st.session_state["authenticated"] = False
            st.session_state["user_email"]    = ""
            st.session_state["page"]          = "login"
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# DATA LOADING (cached)
# ══════════════════════════════════════════════════════════════════════════════

@st.cache_data
def load_data():
    return pd.read_excel("website_performance_sample_dataset.xlsx")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: HISTORICAL DATASET DASHBOARD  (all original content — unchanged)
# ══════════════════════════════════════════════════════════════════════════════

def show_dashboard():
    _sidebar_nav()

    df = load_data()

    # ── Title ─────────────────────────────────────────────────────────────────
    st.title("🌐 Website Performance Analyzer")
    st.markdown("Explore and analyse historical website performance data from the uploaded dataset.")
    st.divider()

    # ── Section 1–4: KPI Metrics ──────────────────────────────────────────────
    st.subheader("📊 Key Performance Metrics")
    st.caption("Summary statistics calculated from all 120 records in the dataset.")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(label="📋 Total Records", value=len(df))

    with col2:
        avg_load = df["load_time_seconds"].mean()
        st.metric(label="⏱️ Avg Load Time", value=f"{avg_load:.2f} sec",
                  help="Average page load time across all measurements.")

    with col3:
        avg_response = df["server_response_time_ms"].mean()
        st.metric(label="🖥️ Avg Server Response", value=f"{avg_response:.0f} ms",
                  help="Average time for the server to send the first byte.")

    with col4:
        avg_uptime = df["uptime_percent"].mean()
        st.metric(label="✅ Avg Uptime", value=f"{avg_uptime:.2f} %",
                  help="Average availability across all tracked websites.")

    st.divider()

    # ── Section 5 & 6: Charts row ─────────────────────────────────────────────
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("🏷️ Website Performance Categories")
        st.caption("Proportion of records rated Good, Needs Improvement, or Poor.")
        category_counts = df["performance_category"].value_counts().reset_index()
        category_counts.columns = ["Category", "Count"]
        fig_pie = px.pie(
            category_counts,
            names="Category",
            values="Count",
            color="Category",
            color_discrete_map={
                "Good": "#27ae60",
                "Needs Improvement": "#e67e22",
                "Poor": "#c0392b",
            },
            hole=0.42,
            title="Distribution of Performance Categories",
        )
        fig_pie.update_traces(
            textinfo="label+percent",
            textfont_size=13,
            hovertemplate="<b>%{label}</b><br>Records: %{value}<br>Share: %{percent}<extra></extra>",
            pull=[0.03, 0.03, 0.03],
        )
        fig_pie.update_layout(
            margin=dict(t=50, b=30, l=20, r=20),
            legend=dict(orientation="h", yanchor="bottom", y=-0.15,
                        xanchor="center", x=0.5, font=dict(size=12)),
            paper_bgcolor="white",
            font=dict(family="Segoe UI, Arial, sans-serif", size=12),
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_right:
        st.subheader("⏱️ Avg Load Time by Website")
        st.caption("Average load time per website — slowest at the top.")
        avg_load_per_site = (
            df.groupby("website_url")["load_time_seconds"]
            .mean().reset_index()
            .sort_values("load_time_seconds", ascending=False)
        )
        avg_load_per_site["website_url"] = avg_load_per_site["website_url"].str.replace(
            "https://", "", regex=False
        )
        fig_bar = px.bar(
            avg_load_per_site,
            x="load_time_seconds",
            y="website_url",
            orientation="h",
            text=avg_load_per_site["load_time_seconds"].round(2).astype(str) + " s",
            labels={"load_time_seconds": "Avg Load Time (sec)", "website_url": "Website"},
            color="load_time_seconds",
            color_continuous_scale="RdYlGn_r",
            title="Average Page Load Time per Website",
        )
        fig_bar.update_traces(
            textposition="outside", textfont_size=11,
            hovertemplate="<b>%{y}</b><br>Avg Load Time: %{x:.2f} sec<extra></extra>",
        )
        fig_bar.update_layout(
            margin=dict(t=50, b=20, l=10, r=80),
            coloraxis_showscale=False,
            xaxis=dict(title="Avg Load Time (seconds)", showgrid=True,
                       gridcolor="#f0f0f0", gridwidth=1),
            yaxis=dict(title="", tickfont=dict(size=11)),
            paper_bgcolor="white", plot_bgcolor="white",
            font=dict(family="Segoe UI, Arial, sans-serif", size=12),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    st.divider()

    # ── Section 7: HTTP Status Code Distribution ──────────────────────────────
    st.subheader("🔢 HTTP Status Code Distribution")
    st.caption("Count of each HTTP response code across all 120 records.")

    status_counts = df["http_status_code"].astype(int).value_counts().reset_index()
    status_counts.columns = ["HTTP Status Code", "Count"]
    status_counts = status_counts.sort_values("HTTP Status Code")

    status_labels = {
        200: "200 – OK\n(Successful Request)",
        301: "301 – Moved\nPermanently",
        404: "404 – Not Found",
        500: "500 – Internal\nServer Error",
        503: "503 – Service\nUnavailable",
    }
    status_counts["Status Label"] = status_counts["HTTP Status Code"].map(status_labels)

    status_color_map = {
        "200 – OK\n(Successful Request)": "#27ae60",
        "301 – Moved\nPermanently":       "#2980b9",
        "404 – Not Found":                "#e67e22",
        "500 – Internal\nServer Error":   "#c0392b",
        "503 – Service\nUnavailable":     "#8e44ad",
    }
    status_counts["color"] = status_counts["Status Label"].map(status_color_map)

    fig_status = px.bar(
        status_counts,
        x="Status Label", y="Count", text="Count",
        color="Status Label", color_discrete_map=status_color_map,
        labels={"Status Label": "HTTP Status Code", "Count": "Number of Records"},
        title="HTTP Status Code Distribution",
    )
    fig_status.update_traces(
        textposition="outside", textfont_size=13,
        hovertemplate="<b>%{x}</b><br>Occurrences: %{y}<extra></extra>",
    )
    fig_status.update_layout(
        xaxis=dict(type="category", tickangle=0, tickfont=dict(size=11),
                   title="HTTP Status Code"),
        yaxis=dict(title="Number of Records", showgrid=True,
                   gridcolor="#f0f0f0", gridwidth=1),
        showlegend=False,
        margin=dict(t=60, b=20, l=20, r=20),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Segoe UI, Arial, sans-serif", size=12),
    )
    st.plotly_chart(fig_status, use_container_width=True)

    st.divider()

    # ── HTTP Status Code Intelligence ─────────────────────────────────────────
    st.title("🚦 HTTP Status Code Intelligence")
    st.markdown("Monitor successful requests, redirects and website errors.")

    df["http_status_code"] = pd.to_numeric(df["http_status_code"])

    success_count      = df[df["http_status_code"].between(200, 299)].shape[0]
    redirect_count     = df[df["http_status_code"].between(300, 399)].shape[0]
    client_error_count = df[df["http_status_code"].between(400, 499)].shape[0]
    server_error_count = df[df["http_status_code"].between(500, 599)].shape[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("✅ Successful (2xx)",    success_count,
              help="HTTP 200-range responses — the page loaded correctly.")
    c2.metric("🔄 Redirects (3xx)",     redirect_count,
              help="HTTP 300-range responses — the URL was redirected.")
    c3.metric("⚠️ Client Errors (4xx)", client_error_count,
              help="HTTP 400-range errors — typically broken links (404).")
    c4.metric("🚨 Server Errors (5xx)", server_error_count,
              help="HTTP 500-range errors — server-side failures (500, 503).")

    st.divider()

    # ── Error Investigation ────────────────────────────────────────────────────
    st.subheader("🔍 Error Investigation Center")
    st.caption("Filter error records by HTTP status code to identify affected websites.")

    status_options  = ["All Error Codes", 404, 500, 503]
    selected_status = st.selectbox("Select an HTTP status code", status_options)
    error_data      = df[df["http_status_code"] >= 400].copy()

    if selected_status != "All Error Codes":
        error_data = error_data[error_data["http_status_code"] == selected_status]

    if not error_data.empty:
        st.write("Websites affected by the selected errors:")
        st.dataframe(
            error_data[["website_url", "timestamp", "http_status_code",
                         "server_response_time_ms", "performance_score"]],
            use_container_width=True, hide_index=True,
        )

        error_sites = (
            error_data.groupby("website_url").size()
            .reset_index(name="Error Count")
            .sort_values("Error Count", ascending=False)
        )
        fig_errors = px.bar(
            error_sites, x="website_url", y="Error Count",
            color="Error Count", title="Number of HTTP Errors per Website",
            text="Error Count", color_continuous_scale="Reds",
            labels={"website_url": "Website", "Error Count": "Number of Errors"},
        )
        fig_errors.update_traces(
            textposition="outside", textfont_size=12,
            hovertemplate="<b>%{x}</b><br>Errors: %{y}<extra></extra>",
        )
        fig_errors.update_layout(
            xaxis=dict(title="Website", tickangle=-30, tickfont=dict(size=10),
                       showgrid=False),
            yaxis=dict(title="Number of Errors", showgrid=True,
                       gridcolor="#f0f0f0", gridwidth=1),
            coloraxis_showscale=False,
            margin=dict(t=60, b=80, l=20, r=20),
            paper_bgcolor="white", plot_bgcolor="white",
            font=dict(family="Segoe UI, Arial, sans-serif", size=12),
        )
        st.plotly_chart(fig_errors, use_container_width=True)
    else:
        st.success("No matching errors found in the selected records.")

    st.divider()

    # ── Error Trend Analysis ───────────────────────────────────────────────────
    st.subheader("📈 Error Trend Analysis")
    st.caption("Daily count of HTTP errors over time, broken down by status code.")

    trend_data = df[df["http_status_code"] >= 400].copy()
    trend_data["date"] = pd.to_datetime(trend_data["timestamp"]).dt.date

    if not trend_data.empty:
        trend_data["Status Code"] = trend_data["http_status_code"].astype(str)
        daily_errors = (
            trend_data.groupby(["date", "Status Code"]).size()
            .reset_index(name="Error Count")
        )
        trend_color_map = {"404": "#e67e22", "500": "#c0392b", "503": "#8e44ad"}
        fig_trend = px.line(
            daily_errors, x="date", y="Error Count", color="Status Code",
            markers=True, title="Daily HTTP Error Trends",
            color_discrete_map=trend_color_map,
            labels={"date": "Date", "Error Count": "Number of Errors",
                    "Status Code": "HTTP Code"},
        )
        fig_trend.update_traces(
            line=dict(width=2.5), marker=dict(size=8, symbol="circle"),
            hovertemplate="<b>%{fullData.name}</b><br>Date: %{x}<br>Errors: %{y}<extra></extra>",
        )
        fig_trend.update_layout(
            xaxis=dict(title="Date", showgrid=True, gridcolor="#f0f0f0",
                       tickangle=-30, tickfont=dict(size=10)),
            yaxis=dict(title="Number of Errors", showgrid=True,
                       gridcolor="#f0f0f0", gridwidth=1, dtick=1),
            legend=dict(title="HTTP Status Code", orientation="h",
                        yanchor="bottom", y=1.02, xanchor="right", x=1,
                        font=dict(size=11)),
            hovermode="x unified",
            margin=dict(t=70, b=60, l=20, r=20),
            paper_bgcolor="white", plot_bgcolor="white",
            font=dict(family="Segoe UI, Arial, sans-serif", size=12),
        )
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("No HTTP errors available for trend analysis.")

    st.divider()

    # ── Website Health Ranking ─────────────────────────────────────────────────
    st.subheader("🏆 Website Health Ranking")
    st.caption("Websites are ranked by error count first, then by lower performance score.")

    health = (
        df.groupby("website_url")
        .agg(
            Total_Records=("record_id", "count"),
            Error_Count=("http_status_code", lambda x: (x >= 400).sum()),
            Avg_Performance_Score=("performance_score", "mean"),
            Avg_Response_Time=("server_response_time_ms", "mean"),
        )
        .reset_index()
    )
    health["Error_Rate_Percent"]    = (health["Error_Count"] / health["Total_Records"] * 100).round(2)
    health["Avg_Performance_Score"] = health["Avg_Performance_Score"].round(2)
    health["Avg_Response_Time"]     = health["Avg_Response_Time"].round(0)
    health = health.sort_values(["Error_Count", "Avg_Performance_Score"],
                                ascending=[False, True])
    st.dataframe(health, use_container_width=True, hide_index=True)

    # ── Smart Website Alert ────────────────────────────────────────────────────
    st.subheader("🚨 Smart Website Health Alert")

    if not health.empty:
        worst_site = health.iloc[0]
        if worst_site["Error_Count"] > 0:
            st.warning(f"Investigation priority: **{worst_site['website_url']}**")
            st.write(f"Recorded errors: {worst_site['Error_Count']}")
            st.write(f"Error rate: {worst_site['Error_Rate_Percent']}%")
            st.write(f"Average performance score: {worst_site['Avg_Performance_Score']}")
            st.info(
                "Suggested action: Investigate the website's HTTP error records "
                "and check its server or page configuration."
            )
        else:
            st.success("No HTTP errors found in the dataset.")

    st.divider()

    # ── Data Table ────────────────────────────────────────────────────────────
    st.subheader("📄 Website Performance Data Table")
    st.caption("Full dataset — sortable and searchable.")

    display_cols = [
        "record_id", "timestamp", "website_url",
        "load_time_seconds", "server_response_time_ms",
        "uptime_percent", "http_status_code",
        "performance_score", "performance_category",
    ]
    st.dataframe(df[display_cols], use_container_width=True, hide_index=True)

    st.divider()

    # ── Smart Performance Recommendations ─────────────────────────────────────
    st.title("💡 Smart Performance Recommendations")
    st.markdown("Automatically analyse website performance and suggest improvements.")

    recommendations = []

    avg_load_time = df["load_time_seconds"].mean()
    if avg_load_time > 3:
        recommendations.append((
            "🚨 Slow Loading Time",
            f"Average loading time is {avg_load_time:.2f} seconds. "
            "Optimize images, reduce unnecessary scripts and improve caching.",
        ))

    avg_response_time = df["server_response_time_ms"].mean()
    if avg_response_time > 500:
        recommendations.append((
            "⚠️ Slow Server Response",
            f"Average server response is {avg_response_time:.0f} ms. "
            "Investigate server performance and database queries.",
        ))

    avg_uptime_check = df["uptime_percent"].mean()
    if avg_uptime_check < 99:
        recommendations.append((
            "🚨 Low Website Uptime",
            f"Average uptime is {avg_uptime_check:.2f}%. "
            "Check server stability and downtime issues.",
        ))

    error_count = (df["http_status_code"] >= 400).sum()
    if error_count > 0:
        recommendations.append((
            "🔴 HTTP Errors Detected",
            f"{error_count} error records found. "
            "Check broken URLs (404) and server errors (500/503).",
        ))

    avg_score = df["performance_score"].mean()
    if avg_score < 70:
        recommendations.append((
            "⚠️ Low Performance Score",
            f"Average performance score is {avg_score:.2f}. "
            "Review loading speed, server response and website resources.",
        ))

    if recommendations:
        st.subheader("🔍 Issues Found and Suggested Actions")
        for title, suggestion in recommendations:
            with st.expander(title, expanded=True):
                st.write(suggestion)
    else:
        st.success(
            "Excellent! No major performance issues were detected "
            "based on the current thresholds."
        )

    st.divider()

    # ══════════════════════════════════════════════════════════════════════════
    # STATISTICAL ANALYSIS SECTION
    # ══════════════════════════════════════════════════════════════════════════
    st.title("📐 Website Performance Statistical Analysis")
    st.markdown(
        "In-depth statistical analysis of the dataset — descriptive statistics, "
        "correlation, website comparisons, and HTTP error breakdowns."
    )
    st.divider()

    # Numeric columns used throughout this section
    _stat_cols = {
        "load_time_seconds":       "Load Time (sec)",
        "server_response_time_ms": "Server Response Time (ms)",
        "uptime_percent":          "Uptime (%)",
        "performance_score":       "Performance Score",
    }

    # ── 1. Descriptive Statistics ─────────────────────────────────────────────
    st.subheader("1️⃣  Descriptive Statistics")
    st.caption(
        "Mean, median, standard deviation, min, max and 90th percentile "
        "for the four key numeric columns."
    )

    stat_rows = []
    for col, label in _stat_cols.items():
        s = df[col].dropna()
        stat_rows.append({
            "Metric":          label,
            "Mean":            round(s.mean(), 3),
            "Median":          round(s.median(), 3),
            "Std Dev":         round(s.std(), 3),
            "Min":             round(s.min(), 3),
            "Max":             round(s.max(), 3),
            "90th Percentile": round(s.quantile(0.90), 3),
        })

    stat_df = pd.DataFrame(stat_rows)
    st.dataframe(stat_df, use_container_width=True, hide_index=True)
    st.divider()

    # ── 2. Correlation Analysis ───────────────────────────────────────────────
    st.subheader("2️⃣  Correlation Analysis — Load Time vs Performance Score")
    st.caption(
        "Pearson correlation coefficient between page load time (seconds) "
        "and the overall performance score."
    )

    corr_val = df["load_time_seconds"].corr(df["performance_score"])

    # Interpret the correlation
    if corr_val >= 0.7:
        corr_strength  = "strong positive"
        corr_meaning   = (
            "As load time increases, performance scores also tend to increase. "
            "This would be unusual and may indicate a data anomaly."
        )
    elif corr_val >= 0.4:
        corr_strength  = "moderate positive"
        corr_meaning   = "There is a moderate tendency for higher load times to accompany higher scores."
    elif corr_val >= 0.1:
        corr_strength  = "weak positive"
        corr_meaning   = "Load time and performance score have a weak positive relationship."
    elif corr_val >= -0.1:
        corr_strength  = "negligible / no"
        corr_meaning   = "Load time and performance score show virtually no linear relationship."
    elif corr_val >= -0.4:
        corr_strength  = "weak negative"
        corr_meaning   = "There is a slight tendency for higher load times to accompany lower scores."
    elif corr_val >= -0.7:
        corr_strength  = "moderate negative"
        corr_meaning   = (
            "Websites with higher load times tend to have moderately lower performance scores."
        )
    else:
        corr_strength  = "strong negative"
        corr_meaning   = (
            "Websites with higher load times strongly tend to have lower performance scores. "
            "Reducing load time is likely to improve the overall performance score."
        )

    cc1, cc2 = st.columns([1, 2])
    with cc1:
        sign_color = "#27ae60" if corr_val >= 0 else "#c0392b"
        st.markdown(
            f"""
            <div style="border:1px solid #e5e7eb;border-radius:10px;
                        padding:20px;text-align:center;background:#f8f9fa;">
                <div style="font-size:40px;font-weight:700;color:{sign_color};">
                    {corr_val:.4f}
                </div>
                <div style="font-size:13px;color:#57606a;margin-top:4px;">
                    Pearson r
                </div>
                <div style="font-size:13px;font-weight:600;margin-top:6px;">
                    {corr_strength.title()} Correlation
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with cc2:
        st.markdown(f"**Interpretation:** {corr_meaning}")
        if corr_val <= -0.5:
            st.info(
                "A strong negative correlation means load time is one of the most "
                "significant factors affecting performance score in this dataset."
            )

    # Scatter plot — load time vs performance score
    fig_corr = px.scatter(
        df,
        x="load_time_seconds",
        y="performance_score",
        color="performance_category",
        color_discrete_map={
            "Good": "#27ae60",
            "Needs Improvement": "#e67e22",
            "Poor": "#c0392b",
        },
        trendline="ols",
        trendline_color_override="#2980b9",
        labels={
            "load_time_seconds": "Load Time (seconds)",
            "performance_score": "Performance Score",
            "performance_category": "Category",
        },
        title=f"Load Time vs Performance Score  (r = {corr_val:.4f})",
        hover_data=["website_url"],
    )
    fig_corr.update_traces(
        selector=dict(mode="markers"),
        marker=dict(size=8, opacity=0.75),
    )
    fig_corr.update_layout(
        paper_bgcolor="white", plot_bgcolor="white",
        xaxis=dict(showgrid=True, gridcolor="#f0f0f0"),
        yaxis=dict(showgrid=True, gridcolor="#f0f0f0"),
        font=dict(family="Segoe UI, Arial, sans-serif", size=12),
        margin=dict(t=60, b=40, l=20, r=20),
        legend=dict(orientation="h", y=-0.2),
    )
    st.plotly_chart(fig_corr, use_container_width=True)
    st.divider()

    # ── 3. Website-wise Statistical Comparison ────────────────────────────────
    st.subheader("3️⃣  Website-wise Statistical Comparison")
    st.caption("Average load time and performance score for each of the 10 tracked websites.")

    site_stats = (
        df.groupby("website_url")
        .agg(
            Avg_Load_Time   =("load_time_seconds",       "mean"),
            Avg_Perf_Score  =("performance_score",       "mean"),
            Std_Load_Time   =("load_time_seconds",       "std"),
            Std_Perf_Score  =("performance_score",       "std"),
            Record_Count    =("record_id",               "count"),
        )
        .reset_index()
    )
    site_stats["Avg_Load_Time"]  = site_stats["Avg_Load_Time"].round(3)
    site_stats["Avg_Perf_Score"] = site_stats["Avg_Perf_Score"].round(2)
    site_stats["Std_Load_Time"]  = site_stats["Std_Load_Time"].round(3)
    site_stats["Std_Perf_Score"] = site_stats["Std_Perf_Score"].round(2)
    site_stats["Short_URL"]      = site_stats["website_url"].str.replace("https://", "", regex=False)

    best_site  = site_stats.loc[site_stats["Avg_Perf_Score"].idxmax(), "Short_URL"]
    worst_site_name = site_stats.loc[site_stats["Avg_Perf_Score"].idxmin(), "Short_URL"]
    best_score = site_stats["Avg_Perf_Score"].max()
    worst_score= site_stats["Avg_Perf_Score"].min()

    hi1, hi2 = st.columns(2)
    hi1.metric("🥇 Highest Avg Performance Score",
               f"{best_score:.2f}", delta=f"{best_site}")
    hi2.metric("⚠️ Lowest Avg Performance Score",
               f"{worst_score:.2f}", delta=f"{worst_site_name}", delta_color="inverse")

    # Side-by-side comparison bar charts
    ws_left, ws_right = st.columns(2)

    with ws_left:
        avg_load_sorted = site_stats.sort_values("Avg_Load_Time", ascending=False)
        fig_wl = px.bar(
            avg_load_sorted,
            x="Avg_Load_Time",
            y="Short_URL",
            orientation="h",
            text=avg_load_sorted["Avg_Load_Time"].round(2).astype(str) + " s",
            color="Avg_Load_Time",
            color_continuous_scale="RdYlGn_r",
            labels={"Avg_Load_Time": "Avg Load Time (sec)", "Short_URL": "Website"},
            title="Avg Load Time per Website",
        )
        fig_wl.update_traces(
            textposition="outside", textfont_size=11,
            hovertemplate="<b>%{y}</b><br>Avg Load: %{x:.3f} sec<extra></extra>",
        )
        fig_wl.update_layout(
            coloraxis_showscale=False,
            xaxis=dict(title="Avg Load Time (sec)", showgrid=True, gridcolor="#f0f0f0"),
            yaxis=dict(title=""),
            paper_bgcolor="white", plot_bgcolor="white",
            font=dict(family="Segoe UI, Arial, sans-serif", size=11),
            margin=dict(t=50, b=20, l=10, r=70),
        )
        st.plotly_chart(fig_wl, use_container_width=True)

    with ws_right:
        avg_score_sorted = site_stats.sort_values("Avg_Perf_Score", ascending=False)
        fig_ws = px.bar(
            avg_score_sorted,
            x="Avg_Perf_Score",
            y="Short_URL",
            orientation="h",
            text=avg_score_sorted["Avg_Perf_Score"].round(2).astype(str),
            color="Avg_Perf_Score",
            color_continuous_scale="RdYlGn",
            labels={"Avg_Perf_Score": "Avg Performance Score", "Short_URL": "Website"},
            title="Avg Performance Score per Website",
        )
        fig_ws.update_traces(
            textposition="outside", textfont_size=11,
            hovertemplate="<b>%{y}</b><br>Avg Score: %{x:.2f}<extra></extra>",
        )
        fig_ws.update_layout(
            coloraxis_showscale=False,
            xaxis=dict(title="Avg Performance Score", showgrid=True, gridcolor="#f0f0f0"),
            yaxis=dict(title=""),
            paper_bgcolor="white", plot_bgcolor="white",
            font=dict(family="Segoe UI, Arial, sans-serif", size=11),
            margin=dict(t=50, b=20, l=10, r=70),
        )
        st.plotly_chart(fig_ws, use_container_width=True)

    st.divider()

    # ── 4. HTTP Error Statistics ──────────────────────────────────────────────
    st.subheader("4️⃣  HTTP Error Statistics")
    st.caption("Breakdown of HTTP error records across all 120 measurements.")

    total_records  = len(df)
    total_errors   = int((df["http_status_code"] >= 400).sum())
    client_errors  = int(df["http_status_code"].between(400, 499).sum())
    server_errors  = int(df["http_status_code"].between(500, 599).sum())
    error_pct      = round(total_errors / total_records * 100, 2)

    err_counts     = df[df["http_status_code"] >= 400]["http_status_code"].value_counts()
    most_frequent  = int(err_counts.index[0]) if not err_counts.empty else "N/A"
    most_freq_count= int(err_counts.iloc[0]) if not err_counts.empty else 0

    ec1, ec2, ec3, ec4 = st.columns(4)
    ec1.metric("Total HTTP Errors",   total_errors,
               help="Records with HTTP status code >= 400.")
    ec2.metric("4xx Client Errors",   client_errors,
               help="Errors caused by the client — e.g. 404 Not Found.")
    ec3.metric("5xx Server Errors",   server_errors,
               help="Errors caused by the server — e.g. 500, 503.")
    ec4.metric("Error Rate",          f"{error_pct}%",
               help="Percentage of all records that are HTTP errors.")

    st.markdown(
        f"**Most frequent error code:** HTTP **{most_frequent}** "
        f"({most_freq_count} occurrences)"
    )
    st.divider()

    # ── 5. Automatic Statistical Insights ────────────────────────────────────
    st.subheader("5️⃣  Automatic Statistical Insights")
    st.caption("Observations generated automatically from the calculated statistics.")

    load_mean  = df["load_time_seconds"].mean()
    load_std   = df["load_time_seconds"].std()
    score_mean = df["performance_score"].mean()
    score_std  = df["performance_score"].std()
    cv_score   = (score_std / score_mean) * 100   # coefficient of variation

    insights = []

    # Insight 1 — load time
    if load_mean > 4:
        insights.append(
            f"**Slow average load time:** The dataset average load time is **{load_mean:.2f} sec**, "
            "which is above the recommended 3-second threshold. This is likely contributing "
            "to lower performance scores."
        )
    elif load_mean > 3:
        insights.append(
            f"**Moderate load time:** The average load time is **{load_mean:.2f} sec**, "
            "slightly above the 3-second recommendation. Some websites in the dataset "
            "may need optimisation."
        )
    else:
        insights.append(
            f"**Good average load time:** The average load time is **{load_mean:.2f} sec**, "
            "within the recommended 3-second threshold."
        )

    # Insight 2 — performance score variability
    if cv_score > 20:
        insights.append(
            f"**High score variability:** The performance score has a standard deviation of "
            f"**{score_std:.2f}** (coefficient of variation: {cv_score:.1f}%). "
            "Scores vary significantly across websites, suggesting inconsistent optimisation."
        )
    else:
        insights.append(
            f"**Consistent scores:** The performance score standard deviation is **{score_std:.2f}** "
            f"(coefficient of variation: {cv_score:.1f}%), indicating relatively consistent "
            "performance across the tracked websites."
        )

    # Insight 3 — best performing website
    insights.append(
        f"**Best performing website:** **{best_site}** has the highest average performance "
        f"score of **{best_score:.2f}**, making it the top performer in the dataset."
    )

    # Insight 4 — correlation insight
    if corr_val <= -0.5:
        insights.append(
            f"**Load time strongly predicts performance:** The Pearson correlation between "
            f"load time and performance score is **{corr_val:.4f}**, a strong negative relationship. "
            "This confirms that reducing page load time is the single most effective way to "
            "improve performance scores in this dataset."
        )
    elif corr_val <= -0.3:
        insights.append(
            f"**Moderate negative correlation (r = {corr_val:.4f}):** Websites with higher load "
            "times tend to have lower performance scores. Improving load speed is recommended."
        )
    else:
        insights.append(
            f"**Weak correlation (r = {corr_val:.4f}):** Load time and performance score do not "
            "strongly correlate in this dataset. Other factors may be influencing the score."
        )

    # Insight 5 — error rate
    if error_pct > 20:
        insights.append(
            f"**High error rate:** {error_pct}% of all records are HTTP errors. "
            "Investigate the websites generating the most 4xx and 5xx responses."
        )
    elif error_pct > 10:
        insights.append(
            f"**Moderate error rate:** {error_pct}% of records are HTTP errors. "
            "Some websites have recurring error patterns that should be reviewed."
        )
    else:
        insights.append(
            f"**Low error rate:** Only {error_pct}% of records are HTTP errors, "
            "indicating generally healthy HTTP response behaviour."
        )

    for i, text in enumerate(insights, 1):
        st.markdown(f"{i}. {text}")

    st.divider()

    # ── 6. Distribution Charts ────────────────────────────────────────────────
    st.subheader("6️⃣  Distribution Charts")
    st.caption(
        "Histograms showing the distribution of performance scores and load times "
        "across all 120 records."
    )

    dist_left, dist_right = st.columns(2)

    with dist_left:
        fig_dist_score = px.histogram(
            df,
            x="performance_score",
            nbins=20,
            color_discrete_sequence=["#1a73e8"],
            labels={"performance_score": "Performance Score", "count": "Number of Records"},
            title="Performance Score Distribution",
        )
        fig_dist_score.update_traces(
            hovertemplate="Score range: %{x}<br>Records: %{y}<extra></extra>",
        )
        # Mark the mean
        fig_dist_score.add_vline(
            x=score_mean,
            line_dash="dash",
            line_color="#c0392b",
            annotation_text=f"Mean: {score_mean:.1f}",
            annotation_position="top right",
        )
        fig_dist_score.update_layout(
            paper_bgcolor="white", plot_bgcolor="white",
            xaxis=dict(title="Performance Score", showgrid=True, gridcolor="#f0f0f0"),
            yaxis=dict(title="Number of Records", showgrid=True, gridcolor="#f0f0f0"),
            font=dict(family="Segoe UI, Arial, sans-serif", size=12),
            margin=dict(t=60, b=40, l=20, r=20),
        )
        st.plotly_chart(fig_dist_score, use_container_width=True)

    with dist_right:
        fig_dist_load = px.histogram(
            df,
            x="load_time_seconds",
            nbins=20,
            color_discrete_sequence=["#e67e22"],
            labels={"load_time_seconds": "Load Time (sec)", "count": "Number of Records"},
            title="Load Time Distribution",
        )
        fig_dist_load.update_traces(
            hovertemplate="Load time range: %{x} sec<br>Records: %{y}<extra></extra>",
        )
        # Mark the mean
        fig_dist_load.add_vline(
            x=load_mean,
            line_dash="dash",
            line_color="#c0392b",
            annotation_text=f"Mean: {load_mean:.2f}s",
            annotation_position="top right",
        )
        fig_dist_load.update_layout(
            paper_bgcolor="white", plot_bgcolor="white",
            xaxis=dict(title="Load Time (seconds)", showgrid=True, gridcolor="#f0f0f0"),
            yaxis=dict(title="Number of Records", showgrid=True, gridcolor="#f0f0f0"),
            font=dict(family="Segoe UI, Arial, sans-serif", size=12),
            margin=dict(t=60, b=40, l=20, r=20),
        )
        st.plotly_chart(fig_dist_load, use_container_width=True)

    st.divider()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: LIVE WEBSITE ANALYSIS  (all original content — unchanged)
# ══════════════════════════════════════════════════════════════════════════════

def _build_metrics_chart(result: dict):
    """Bar chart of Core Web Vitals vs Lighthouse 'Good' thresholds."""
    metrics = [
        {"Metric": "First Contentful Paint",   "Actual (ms)": result["fcp_ms"] or 0,
         "Good Threshold": 1800, "Display": result["fcp_display"]},
        {"Metric": "Largest Contentful Paint", "Actual (ms)": result["lcp_ms"] or 0,
         "Good Threshold": 2500, "Display": result["lcp_display"]},
        {"Metric": "Speed Index",              "Actual (ms)": result["speed_index_ms"] or 0,
         "Good Threshold": 3400, "Display": result["speed_index_display"]},
        {"Metric": "Total Blocking Time",      "Actual (ms)": result["tbt_ms"] or 0,
         "Good Threshold": 200,  "Display": result["tbt_display"]},
    ]
    chart_df = pd.DataFrame(metrics)
    chart_df = chart_df[chart_df["Actual (ms)"] > 0]
    if chart_df.empty:
        return None

    colors = []
    for _, row in chart_df.iterrows():
        ratio = row["Actual (ms)"] / row["Good Threshold"]
        colors.append("#27ae60" if ratio <= 1.0 else ("#e67e22" if ratio <= 2.0 else "#c0392b"))

    fig = px.bar(
        chart_df, x="Metric", y="Actual (ms)", text="Display",
        title=f"Core Web Vitals — {result['strategy']} Analysis",
        labels={"Actual (ms)": "Time (ms)", "Metric": "Lighthouse Metric"},
        color="Metric", color_discrete_sequence=colors,
    )
    for _, row in chart_df.iterrows():
        fig.add_trace(go.Scatter(
            x=[row["Metric"]], y=[row["Good Threshold"]],
            mode="markers",
            marker=dict(symbol="line-ew", size=24, color="#2980b9",
                        line=dict(width=3, color="#2980b9")),
            name="Good Threshold",
            showlegend=(_ == chart_df.index[0]),
            hovertemplate=f"Good threshold: {row['Good Threshold']} ms<extra></extra>",
        ))
    fig.update_traces(
        selector=dict(type="bar"), textposition="outside", textfont_size=12,
        hovertemplate="<b>%{x}</b><br>Actual: %{text}<extra></extra>",
    )
    fig.update_layout(
        xaxis=dict(title="", tickfont=dict(size=11)),
        yaxis=dict(title="Time (milliseconds)", showgrid=True, gridcolor="#f0f0f0"),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Segoe UI, Arial, sans-serif", size=12),
        margin=dict(t=70, b=20, l=20, r=20),
        showlegend=True, legend=dict(orientation="h", y=-0.2),
    )
    return fig


def _lighthouse_recommendations(result: dict) -> list[tuple[str, str]]:
    recs   = []
    audits = result.get("audits", {})
    checks = [
        ("first-contentful-paint",    0.5, "🐢 Slow First Contentful Paint",
         f"FCP is {result['fcp_display']}. Target: under 1.8 s. "
         "Eliminate render-blocking resources and reduce server response time."),
        ("largest-contentful-paint",  0.5, "🖼️ Slow Largest Contentful Paint",
         f"LCP is {result['lcp_display']}. Target: under 2.5 s. "
         "Optimize and preload the largest image or text block above the fold."),
        ("speed-index",               0.5, "⏳ High Speed Index",
         f"Speed Index is {result['speed_index_display']}. Target: under 3.4 s. "
         "Minimize render-blocking resources."),
        ("total-blocking-time",       0.5, "🧱 High Total Blocking Time",
         f"TBT is {result['tbt_display']}. Target: under 200 ms. "
         "Reduce or defer long JavaScript tasks."),
        ("cumulative-layout-shift",   0.5, "📐 Layout Instability Detected",
         f"CLS is {result['cls_display']}. Target: under 0.1. "
         "Set explicit dimensions on images."),
        ("uses-optimized-images",     0.5, "🗜️ Images Not Optimized",
         "Use modern formats (WebP/AVIF) and serve appropriately sized images."),
        ("render-blocking-resources", 0.5, "🚧 Render-Blocking Resources",
         "Inline critical CSS and defer non-critical scripts."),
        ("unused-javascript",         0.5, "📦 Unused JavaScript",
         "Remove or code-split unused JS to reduce parse time."),
        ("uses-text-compression",     0.5, "📄 Text Resources Not Compressed",
         "Enable gzip or Brotli compression on HTML, CSS, and JS files."),
    ]
    for audit_id, threshold, title, advice in checks:
        sc = audits.get(audit_id, {}).get("score")
        if sc is not None and sc < threshold:
            recs.append((title, advice))
    if not recs:
        recs.append(("✅ No Major Issues Detected",
                     "No critical performance issues flagged by Lighthouse. "
                     "Keep monitoring regularly."))
    return recs


def show_live():
    _sidebar_nav()

    _api_key = (
        st.secrets.get("PAGESPEED_API_KEY", "")
        or os.environ.get("PAGESPEED_API_KEY", "")
    )

    st.title("🚀 Live Website Performance Analysis")
    st.markdown(
        "Enter any publicly accessible website URL to run a **real-time Lighthouse audit** "
        "powered by the Google PageSpeed Insights API. "
        "Results are fetched live and are entirely independent of the Excel dataset."
    )

    if not _api_key:
        st.info(
            "ℹ️ **API key not configured.** "
            "Add your Google PageSpeed Insights API key to "
            "`.streamlit/secrets.toml` under `PAGESPEED_API_KEY`, "
            "or set it as an environment variable. "
            "Get a free key at: https://developers.google.com/speed/docs/insights/v5/get-started"
        )

    st.subheader("🔗 Enter a Website URL")

    with st.form(key="live_analysis_form"):
        input_url = st.text_input(
            "Website URL", placeholder="https://example.com",
            help="Enter a full URL starting with https:// or http://",
        )
        strategy_choice = st.radio(
            "Analysis Mode", options=["Desktop", "Mobile"], horizontal=True,
            help="Desktop and Mobile analysis use different Lighthouse profiles.",
        )
        submitted = st.form_submit_button(
            "🔍 Analyze Website", use_container_width=True, type="primary"
        )

    if submitted:
        url_clean = input_url.strip()
        if not url_clean:
            st.error("Please enter a URL before clicking Analyze.")
            st.stop()
        if not is_valid_url(url_clean):
            st.error(
                "Invalid URL. Please enter a full address starting with "
                "`https://` or `http://`, for example: `https://example.com`"
            )
            st.stop()

        strategy  = strategy_choice.lower()
        cache_key = f"{url_clean}|{strategy}"

        if st.session_state.get("_last_analyzed") == cache_key:
            st.info("Showing cached results for this URL and mode (analysed within the last 5 minutes).")

        with st.spinner(f"Running Lighthouse {strategy_choice} audit for **{url_clean}** …"):
            try:
                result = cached_pagespeed(url_clean, strategy, _api_key)
                st.session_state["_last_analyzed"] = cache_key
            except ValueError as e:
                st.error(f"❌ {e}")
                st.stop()
            except PermissionError as e:
                st.error(f"🔑 API Key Problem\n\n{e}")
                st.info(
                    "To fix this:\n"
                    "1. Open `.streamlit/secrets.toml` in the project folder.\n"
                    "2. Replace the value of `PAGESPEED_API_KEY` with your real Google API key.\n"
                    "3. Get a free key at: https://developers.google.com/speed/docs/insights/v5/get-started\n"
                    "4. Restart the Streamlit app."
                )
                st.stop()
            except RuntimeError as e:
                st.error(str(e))
                st.stop()
            except ConnectionError as e:
                st.error(f"❌ {e}")
                st.stop()
            except requests.exceptions.Timeout:
                st.error(
                    "⏱️ The request timed out after 30 seconds. "
                    "The website may be slow or temporarily unavailable."
                )
                st.stop()
            except Exception as e:
                st.error(f"❌ An unexpected error occurred: {e}")
                st.stop()

        st.success(f"✅ Audit complete for **{url_clean}** ({result['strategy']} mode)")
        st.caption(
            "⚡ These are **live Lighthouse results** fetched directly from the "
            "Google PageSpeed Insights API — not from the Excel dataset."
        )

        score = result["performance_score"]
        score_col, _, info_col = st.columns([1, 0.1, 2])
        with score_col:
            color = score_color(score)
            label = score_label(score)
            st.markdown(
                f"""
                <div style="background:{color};border-radius:12px;padding:24px 10px;
                            text-align:center;color:white;
                            font-family:Segoe UI,Arial,sans-serif;">
                    <div style="font-size:48px;font-weight:700;line-height:1">
                        {score if score is not None else "N/A"}
                    </div>
                    <div style="font-size:14px;margin-top:6px;opacity:0.9">
                        Performance Score
                    </div>
                    <div style="font-size:13px;margin-top:4px;font-weight:600">
                        {label}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with info_col:
            st.markdown(
                "**Score ranges:**  \n"
                "🟢 **90–100** — Good  \n"
                "🟠 **50–89** — Needs Improvement  \n"
                "🔴 **0–49** — Poor"
            )
            st.markdown(
                f"**URL analysed:** `{result['url']}`  \n"
                f"**Mode:** {result['strategy']}"
            )

        st.divider()
        st.subheader("📐 Core Web Vitals")
        st.caption("Key timing metrics measured by Google Lighthouse.")
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("First Contentful Paint",   result["fcp_display"],
                  help="Time until the first text or image is painted.")
        m2.metric("Largest Contentful Paint", result["lcp_display"],
                  help="Time until the largest visible content element is rendered.")
        m3.metric("Speed Index",              result["speed_index_display"],
                  help="How quickly page content is visually populated.")
        m4.metric("Total Blocking Time",      result["tbt_display"],
                  help="Total time the main thread was blocked during page load.")
        m5.metric("Cumulative Layout Shift",  result["cls_display"],
                  help="Measures visual stability — lower is better.")

        st.divider()
        fig_cwv = _build_metrics_chart(result)
        if fig_cwv:
            st.subheader("📊 Metrics vs Lighthouse 'Good' Thresholds")
            st.caption(
                "Blue marker (—) = the 'Good' threshold. "
                "Green = passing · Orange = needs improvement · Red = poor."
            )
            st.plotly_chart(fig_cwv, use_container_width=True)

        st.divider()
        st.subheader("💡 Lighthouse-Based Recommendations")
        recs = _lighthouse_recommendations(result)
        for title, suggestion in recs:
            with st.expander(title, expanded=True):
                st.write(suggestion)

    st.divider()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: STATISTICAL ANALYSIS  (standalone page — calls the section inside show_dashboard)
# ══════════════════════════════════════════════════════════════════════════════

def show_stats():
    """
    Standalone page that shows only the Statistical Analysis section.
    Loads the data independently so the section can be navigated to directly
    from the sidebar without opening the full dashboard first.
    """
    _sidebar_nav()
    df = load_data()

    st.title("📐 Website Performance Statistical Analysis")
    st.markdown(
        "In-depth statistical analysis of the dataset — descriptive statistics, "
        "correlation, website comparisons, and HTTP error breakdowns."
    )
    st.divider()

    _stat_cols = {
        "load_time_seconds":       "Load Time (sec)",
        "server_response_time_ms": "Server Response Time (ms)",
        "uptime_percent":          "Uptime (%)",
        "performance_score":       "Performance Score",
    }

    # ── 1. Descriptive Statistics ─────────────────────────────────────────────
    st.subheader("1️⃣  Descriptive Statistics")
    st.caption(
        "Mean, median, standard deviation, min, max and 90th percentile "
        "for the four key numeric columns."
    )
    stat_rows = []
    for col, label in _stat_cols.items():
        s = df[col].dropna()
        stat_rows.append({
            "Metric":          label,
            "Mean":            round(s.mean(), 3),
            "Median":          round(s.median(), 3),
            "Std Dev":         round(s.std(), 3),
            "Min":             round(s.min(), 3),
            "Max":             round(s.max(), 3),
            "90th Percentile": round(s.quantile(0.90), 3),
        })
    stat_df = pd.DataFrame(stat_rows)
    st.dataframe(stat_df, use_container_width=True, hide_index=True)
    st.divider()

    # ── 2. Correlation Analysis ───────────────────────────────────────────────
    st.subheader("2️⃣  Correlation Analysis — Load Time vs Performance Score")
    st.caption(
        "Pearson correlation coefficient between page load time (seconds) "
        "and the overall performance score."
    )
    corr_val = df["load_time_seconds"].corr(df["performance_score"])
    if   corr_val >= 0.7:  corr_strength = "strong positive";    corr_meaning = "As load time increases, scores also tend to increase. This would be unusual."
    elif corr_val >= 0.4:  corr_strength = "moderate positive";  corr_meaning = "There is a moderate tendency for higher load times to accompany higher scores."
    elif corr_val >= 0.1:  corr_strength = "weak positive";      corr_meaning = "Load time and performance score have a weak positive relationship."
    elif corr_val >= -0.1: corr_strength = "negligible / no";    corr_meaning = "Load time and performance score show virtually no linear relationship."
    elif corr_val >= -0.4: corr_strength = "weak negative";      corr_meaning = "There is a slight tendency for higher load times to accompany lower scores."
    elif corr_val >= -0.7: corr_strength = "moderate negative";  corr_meaning = "Websites with higher load times tend to have moderately lower performance scores."
    else:                  corr_strength = "strong negative";    corr_meaning = "Websites with higher load times strongly tend to have lower performance scores. Reducing load time is likely to improve the overall performance score."

    cc1, cc2 = st.columns([1, 2])
    with cc1:
        sign_color = "#27ae60" if corr_val >= 0 else "#c0392b"
        st.markdown(
            f"""
            <div style="border:1px solid #e5e7eb;border-radius:10px;
                        padding:20px;text-align:center;background:#f8f9fa;">
                <div style="font-size:40px;font-weight:700;color:{sign_color};">
                    {corr_val:.4f}
                </div>
                <div style="font-size:13px;color:#57606a;margin-top:4px;">Pearson r</div>
                <div style="font-size:13px;font-weight:600;margin-top:6px;">
                    {corr_strength.title()} Correlation
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with cc2:
        st.markdown(f"**Interpretation:** {corr_meaning}")
        if corr_val <= -0.5:
            st.info(
                "A strong negative correlation means load time is one of the most "
                "significant factors affecting performance score in this dataset."
            )

    fig_corr = px.scatter(
        df, x="load_time_seconds", y="performance_score",
        color="performance_category",
        color_discrete_map={"Good": "#27ae60", "Needs Improvement": "#e67e22", "Poor": "#c0392b"},
        trendline="ols", trendline_color_override="#2980b9",
        labels={"load_time_seconds": "Load Time (seconds)", "performance_score": "Performance Score",
                "performance_category": "Category"},
        title=f"Load Time vs Performance Score  (r = {corr_val:.4f})",
        hover_data=["website_url"],
    )
    fig_corr.update_traces(selector=dict(mode="markers"), marker=dict(size=8, opacity=0.75))
    fig_corr.update_layout(
        paper_bgcolor="white", plot_bgcolor="white",
        xaxis=dict(showgrid=True, gridcolor="#f0f0f0"),
        yaxis=dict(showgrid=True, gridcolor="#f0f0f0"),
        font=dict(family="Segoe UI, Arial, sans-serif", size=12),
        margin=dict(t=60, b=40, l=20, r=20),
        legend=dict(orientation="h", y=-0.2),
    )
    st.plotly_chart(fig_corr, use_container_width=True)
    st.divider()

    # ── 3. Website-wise Statistical Comparison ────────────────────────────────
    st.subheader("3️⃣  Website-wise Statistical Comparison")
    st.caption("Average load time and performance score for each of the 10 tracked websites.")

    site_stats = (
        df.groupby("website_url")
        .agg(
            Avg_Load_Time  =("load_time_seconds",  "mean"),
            Avg_Perf_Score =("performance_score",  "mean"),
            Std_Load_Time  =("load_time_seconds",  "std"),
            Std_Perf_Score =("performance_score",  "std"),
            Record_Count   =("record_id",          "count"),
        )
        .reset_index()
    )
    for c in ["Avg_Load_Time", "Std_Load_Time"]:
        site_stats[c] = site_stats[c].round(3)
    for c in ["Avg_Perf_Score", "Std_Perf_Score"]:
        site_stats[c] = site_stats[c].round(2)
    site_stats["Short_URL"] = site_stats["website_url"].str.replace("https://", "", regex=False)

    best_site       = site_stats.loc[site_stats["Avg_Perf_Score"].idxmax(), "Short_URL"]
    worst_site_name = site_stats.loc[site_stats["Avg_Perf_Score"].idxmin(), "Short_URL"]
    best_score      = site_stats["Avg_Perf_Score"].max()
    worst_score     = site_stats["Avg_Perf_Score"].min()

    hi1, hi2 = st.columns(2)
    hi1.metric("🥇 Highest Avg Performance Score", f"{best_score:.2f}", delta=f"{best_site}")
    hi2.metric("⚠️ Lowest Avg Performance Score",  f"{worst_score:.2f}",
               delta=f"{worst_site_name}", delta_color="inverse")

    ws_left, ws_right = st.columns(2)
    with ws_left:
        avg_load_sorted = site_stats.sort_values("Avg_Load_Time", ascending=False)
        fig_wl = px.bar(
            avg_load_sorted, x="Avg_Load_Time", y="Short_URL", orientation="h",
            text=avg_load_sorted["Avg_Load_Time"].round(2).astype(str) + " s",
            color="Avg_Load_Time", color_continuous_scale="RdYlGn_r",
            labels={"Avg_Load_Time": "Avg Load Time (sec)", "Short_URL": "Website"},
            title="Avg Load Time per Website",
        )
        fig_wl.update_traces(textposition="outside", textfont_size=11,
                             hovertemplate="<b>%{y}</b><br>Avg Load: %{x:.3f} sec<extra></extra>")
        fig_wl.update_layout(coloraxis_showscale=False,
                             xaxis=dict(title="Avg Load Time (sec)", showgrid=True, gridcolor="#f0f0f0"),
                             yaxis=dict(title=""), paper_bgcolor="white", plot_bgcolor="white",
                             font=dict(family="Segoe UI, Arial, sans-serif", size=11),
                             margin=dict(t=50, b=20, l=10, r=70))
        st.plotly_chart(fig_wl, use_container_width=True)

    with ws_right:
        avg_score_sorted = site_stats.sort_values("Avg_Perf_Score", ascending=False)
        fig_ws = px.bar(
            avg_score_sorted, x="Avg_Perf_Score", y="Short_URL", orientation="h",
            text=avg_score_sorted["Avg_Perf_Score"].round(2).astype(str),
            color="Avg_Perf_Score", color_continuous_scale="RdYlGn",
            labels={"Avg_Perf_Score": "Avg Performance Score", "Short_URL": "Website"},
            title="Avg Performance Score per Website",
        )
        fig_ws.update_traces(textposition="outside", textfont_size=11,
                             hovertemplate="<b>%{y}</b><br>Avg Score: %{x:.2f}<extra></extra>")
        fig_ws.update_layout(coloraxis_showscale=False,
                             xaxis=dict(title="Avg Performance Score", showgrid=True, gridcolor="#f0f0f0"),
                             yaxis=dict(title=""), paper_bgcolor="white", plot_bgcolor="white",
                             font=dict(family="Segoe UI, Arial, sans-serif", size=11),
                             margin=dict(t=50, b=20, l=10, r=70))
        st.plotly_chart(fig_ws, use_container_width=True)

    st.divider()

    # ── 4. HTTP Error Statistics ──────────────────────────────────────────────
    st.subheader("4️⃣  HTTP Error Statistics")
    st.caption("Breakdown of HTTP error records across all 120 measurements.")

    total_records = len(df)
    total_errors  = int((df["http_status_code"] >= 400).sum())
    client_errors = int(df["http_status_code"].between(400, 499).sum())
    server_errors = int(df["http_status_code"].between(500, 599).sum())
    error_pct     = round(total_errors / total_records * 100, 2)
    err_counts    = df[df["http_status_code"] >= 400]["http_status_code"].value_counts()
    most_frequent = int(err_counts.index[0]) if not err_counts.empty else "N/A"
    most_freq_count = int(err_counts.iloc[0]) if not err_counts.empty else 0

    ec1, ec2, ec3, ec4 = st.columns(4)
    ec1.metric("Total HTTP Errors",    total_errors,   help="Records with HTTP status >= 400.")
    ec2.metric("4xx Client Errors",    client_errors,  help="e.g. 404 Not Found.")
    ec3.metric("5xx Server Errors",    server_errors,  help="e.g. 500, 503.")
    ec4.metric("Error Rate",           f"{error_pct}%",help="% of all records that are errors.")
    st.markdown(f"**Most frequent error code:** HTTP **{most_frequent}** ({most_freq_count} occurrences)")
    st.divider()

    # ── 5. Automatic Statistical Insights ────────────────────────────────────
    st.subheader("5️⃣  Automatic Statistical Insights")
    st.caption("Observations generated automatically from the calculated statistics.")

    load_mean  = df["load_time_seconds"].mean()
    load_std   = df["load_time_seconds"].std()
    score_mean = df["performance_score"].mean()
    score_std  = df["performance_score"].std()
    cv_score   = (score_std / score_mean) * 100

    insights = []
    if load_mean > 4:
        insights.append(f"**Slow average load time:** The dataset average load time is **{load_mean:.2f} sec**, above the recommended 3-second threshold. This is likely contributing to lower performance scores.")
    elif load_mean > 3:
        insights.append(f"**Moderate load time:** The average load time is **{load_mean:.2f} sec**, slightly above the 3-second recommendation. Some websites may need optimisation.")
    else:
        insights.append(f"**Good average load time:** The average load time is **{load_mean:.2f} sec**, within the recommended 3-second threshold.")

    if cv_score > 20:
        insights.append(f"**High score variability:** Performance score std dev = **{score_std:.2f}** (CV: {cv_score:.1f}%). Scores vary significantly, suggesting inconsistent optimisation.")
    else:
        insights.append(f"**Consistent scores:** Performance score std dev = **{score_std:.2f}** (CV: {cv_score:.1f}%), indicating relatively consistent performance across websites.")

    insights.append(f"**Best performing website:** **{best_site}** has the highest average performance score of **{best_score:.2f}**.")

    if corr_val <= -0.5:
        insights.append(f"**Load time strongly predicts performance:** Pearson r = **{corr_val:.4f}** (strong negative). Reducing load time is the most effective way to improve performance scores in this dataset.")
    elif corr_val <= -0.3:
        insights.append(f"**Moderate negative correlation (r = {corr_val:.4f}):** Websites with higher load times tend to score lower. Improving load speed is recommended.")
    else:
        insights.append(f"**Weak correlation (r = {corr_val:.4f}):** Load time and performance score do not strongly correlate in this dataset.")

    if error_pct > 20:
        insights.append(f"**High error rate:** {error_pct}% of all records are HTTP errors. Investigate websites generating the most 4xx and 5xx responses.")
    elif error_pct > 10:
        insights.append(f"**Moderate error rate:** {error_pct}% of records are HTTP errors. Some websites have recurring error patterns.")
    else:
        insights.append(f"**Low error rate:** Only {error_pct}% of records are HTTP errors, indicating generally healthy HTTP response behaviour.")

    for i, text in enumerate(insights, 1):
        st.markdown(f"{i}. {text}")

    st.divider()

    # ── 6. Distribution Charts ────────────────────────────────────────────────
    st.subheader("6️⃣  Distribution Charts")
    st.caption("Histograms showing the distribution of performance scores and load times across all 120 records.")

    dist_left, dist_right = st.columns(2)
    with dist_left:
        fig_ds = px.histogram(df, x="performance_score", nbins=20,
                              color_discrete_sequence=["#1a73e8"],
                              labels={"performance_score": "Performance Score"},
                              title="Performance Score Distribution")
        fig_ds.update_traces(hovertemplate="Score range: %{x}<br>Records: %{y}<extra></extra>")
        fig_ds.add_vline(x=score_mean, line_dash="dash", line_color="#c0392b",
                         annotation_text=f"Mean: {score_mean:.1f}", annotation_position="top right")
        fig_ds.update_layout(paper_bgcolor="white", plot_bgcolor="white",
                             xaxis=dict(title="Performance Score", showgrid=True, gridcolor="#f0f0f0"),
                             yaxis=dict(title="Number of Records", showgrid=True, gridcolor="#f0f0f0"),
                             font=dict(family="Segoe UI, Arial, sans-serif", size=12),
                             margin=dict(t=60, b=40, l=20, r=20))
        st.plotly_chart(fig_ds, use_container_width=True)

    with dist_right:
        fig_dl = px.histogram(df, x="load_time_seconds", nbins=20,
                              color_discrete_sequence=["#e67e22"],
                              labels={"load_time_seconds": "Load Time (sec)"},
                              title="Load Time Distribution")
        fig_dl.update_traces(hovertemplate="Load time range: %{x} sec<br>Records: %{y}<extra></extra>")
        fig_dl.add_vline(x=load_mean, line_dash="dash", line_color="#c0392b",
                         annotation_text=f"Mean: {load_mean:.2f}s", annotation_position="top right")
        fig_dl.update_layout(paper_bgcolor="white", plot_bgcolor="white",
                             xaxis=dict(title="Load Time (seconds)", showgrid=True, gridcolor="#f0f0f0"),
                             yaxis=dict(title="Number of Records", showgrid=True, gridcolor="#f0f0f0"),
                             font=dict(family="Segoe UI, Arial, sans-serif", size=12),
                             margin=dict(t=60, b=40, l=20, r=20))
        st.plotly_chart(fig_dl, use_container_width=True)

    st.divider()


# ══════════════════════════════════════════════════════════════════════════════
# ROUTER — decides which page to render
# ══════════════════════════════════════════════════════════════════════════════

page = st.session_state["page"]

if not st.session_state["authenticated"]:
    show_login()
elif page == "welcome":
    show_welcome()
elif page == "dashboard":
    show_dashboard()
elif page == "stats":
    show_stats()
elif page == "live":
    show_live()
else:
    show_welcome()
