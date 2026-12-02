import streamlit as st
import pandas as pd
import plotly.express as px

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="WebPulse | Performance Analytics",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Load data ─────────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_excel("website_performance_sample_dataset.xlsx")
    return df

df = load_data()

# ── Title ─────────────────────────────────────────────────────────────────────
st.title("🌐 Website Performance Analyzer")
st.markdown("A simple dashboard to explore and analyse website performance data.")
st.divider()

# ── Section 1–4: KPI Metrics ──────────────────────────────────────────────────
st.subheader("📊 Key Performance Metrics")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        label="📋 Total Records",
        value=len(df),
    )

with col2:
    avg_load = df["load_time_seconds"].mean()
    st.metric(
        label="⏱️ Avg Load Time",
        value=f"{avg_load:.2f} sec",
    )

with col3:
    avg_response = df["server_response_time_ms"].mean()
    st.metric(
        label="🖥️ Avg Server Response",
        value=f"{avg_response:.0f} ms",
    )

with col4:
    avg_uptime = df["uptime_percent"].mean()
    st.metric(
        label="✅ Avg Uptime",
        value=f"{avg_uptime:.2f} %",
    )

st.divider()

# ── Section 5 & 6: Charts row 1 ───────────────────────────────────────────────
col_left, col_right = st.columns(2)

# Section 5 – Performance Categories
with col_left:
    st.subheader("🏷️ Website Performance Categories")
    category_counts = df["performance_category"].value_counts().reset_index()
    category_counts.columns = ["Category", "Count"]
    fig_pie = px.pie(
        category_counts,
        names="Category",
        values="Count",
        color="Category",
        color_discrete_map={
            "Good": "#2ecc71",
            "Needs Improvement": "#f39c12",
            "Poor": "#e74c3c",
        },
        hole=0.4,
    )
    fig_pie.update_layout(margin=dict(t=20, b=20))
    st.plotly_chart(fig_pie, use_container_width=True)

# Section 6 – Loading Time Comparison
with col_right:
    st.subheader("⏱️ Avg Load Time by Website")
    avg_load_per_site = (
        df.groupby("website_url")["load_time_seconds"]
        .mean()
        .reset_index()
        .sort_values("load_time_seconds", ascending=False)
    )
    avg_load_per_site["website_url"] = avg_load_per_site["website_url"].str.replace("https://", "", regex=False)
    fig_bar = px.bar(
        avg_load_per_site,
        x="load_time_seconds",
        y="website_url",
        orientation="h",
        labels={"load_time_seconds": "Avg Load Time (sec)", "website_url": "Website"},
        color="load_time_seconds",
        color_continuous_scale="RdYlGn_r",
    )
    fig_bar.update_layout(margin=dict(t=20, b=20), coloraxis_showscale=False)
    st.plotly_chart(fig_bar, use_container_width=True)

st.divider()

# ── Section 7: HTTP Status Code Distribution ──────────────────────────────────
st.subheader("🔢 HTTP Status Code Distribution")

status_counts = df["http_status_code"].astype(int).value_counts().reset_index()
status_counts.columns = ["HTTP Status Code", "Count"]
status_counts = status_counts.sort_values("HTTP Status Code")

fig_status = px.bar(
    status_counts,
    x="HTTP Status Code",
    y="Count",
    text="Count",
    color="HTTP Status Code",
    color_continuous_scale="Blues",
    labels={"HTTP Status Code": "HTTP Status Code", "Count": "Number of Records"},
)
fig_status.update_traces(textposition="outside")
fig_status.update_layout(
    xaxis=dict(type="category"),
    coloraxis_showscale=False,
    margin=dict(t=20, b=20),
)
st.plotly_chart(fig_status, use_container_width=True)

st.divider()
# ── Section 8: HTTP Status Code Intelligence ──────────────────────────────

st.title("🚦 HTTP Status Code Intelligence")
st.markdown("Monitor successful requests, redirects and website errors.")

# Convert status codes into numeric values
df["http_status_code"] = pd.to_numeric(df["http_status_code"])

# Count status code groups
success_count = df[df["http_status_code"].between(200, 299)].shape[0]
redirect_count = df[df["http_status_code"].between(300, 399)].shape[0]
client_error_count = df[df["http_status_code"].between(400, 499)].shape[0]
server_error_count = df[df["http_status_code"].between(500, 599)].shape[0]

# KPI cards
c1, c2, c3, c4 = st.columns(4)

c1.metric("✅ Successful (2xx)", success_count)
c2.metric("🔄 Redirects (3xx)", redirect_count)
c3.metric("⚠️ Client Errors (4xx)", client_error_count)
c4.metric("🚨 Server Errors (5xx)", server_error_count)

st.divider()

# ── Error Investigation ─────────────────────────────────────────────────

st.subheader("🔍 Error Investigation Center")

status_options = ["All Error Codes", 404, 500, 503]

selected_status = st.selectbox(
    "Select an HTTP status code",
    status_options
)

error_data = df[df["http_status_code"] >= 400].copy()

if selected_status != "All Error Codes":
    error_data = error_data[
        error_data["http_status_code"] == selected_status
    ]

if not error_data.empty:

    st.write("Websites affected by the selected errors:")

    st.dataframe(
        error_data[
            ["website_url", "timestamp", "http_status_code",
             "server_response_time_ms", "performance_score"]
        ],
        use_container_width=True,
        hide_index=True
    )

    # Error count by website
    error_sites = (
        error_data.groupby("website_url")
        .size()
        .reset_index(name="Error Count")
        .sort_values("Error Count", ascending=False)
    )

    fig_errors = px.bar(
        error_sites,
        x="website_url",
        y="Error Count",
        color="Error Count",
        title="Errors by Website",
        text="Error Count",
        color_continuous_scale="Reds"
    )

    st.plotly_chart(fig_errors, use_container_width=True)

else:
    st.success("No matching errors found in the selected records.")

st.divider()

# ── Error Trend Analysis ─────────────────────────────────────────────────

st.subheader("📈 Error Trend Analysis")

trend_data = df[df["http_status_code"] >= 400].copy()
trend_data["date"] = pd.to_datetime(
    trend_data["timestamp"]
).dt.date

if not trend_data.empty:

    trend_data["Status Code"] = trend_data[
        "http_status_code"
    ].astype(str)

    daily_errors = (
        trend_data.groupby(["date", "Status Code"])
        .size()
        .reset_index(name="Error Count")
    )

    fig_trend = px.line(
        daily_errors,
        x="date",
        y="Error Count",
        color="Status Code",
        markers=True,
        title="Daily HTTP Error Trends"
    )

    st.plotly_chart(fig_trend, use_container_width=True)

else:
    st.info("No HTTP errors available for trend analysis.")

st.divider()

# ── Website Health Ranking ──────────────────────────────────────────────

st.subheader("🏆 Website Health Ranking")

health = (
    df.groupby("website_url")
    .agg(
        Total_Records=("record_id", "count"),
        Error_Count=("http_status_code",
                     lambda x: (x >= 400).sum()),
        Avg_Performance_Score=("performance_score", "mean"),
        Avg_Response_Time=("server_response_time_ms", "mean")
    )
    .reset_index()
)

health["Error_Rate_Percent"] = (
    health["Error_Count"] / health["Total_Records"] * 100
).round(2)

health["Avg_Performance_Score"] = (
    health["Avg_Performance_Score"].round(2)
)

health["Avg_Response_Time"] = (
    health["Avg_Response_Time"].round(0)
)

health = health.sort_values(
    ["Error_Count", "Avg_Performance_Score"],
    ascending=[False, True]
)

st.caption(
    "Websites are ranked by error count first, "
    "then by lower performance score."
)

st.dataframe(
    health,
    use_container_width=True,
    hide_index=True
)

# ── Smart Website Alert ──────────────────────────────────────────────────

st.subheader("🚨 Smart Website Health Alert")

if not health.empty:

    worst_site = health.iloc[0]

    if worst_site["Error_Count"] > 0:

        st.warning(
            f"Investigation priority: {worst_site['website_url']}"
        )

        st.write(
            f"Recorded errors: {worst_site['Error_Count']}"
        )

        st.write(
            f"Error rate: {worst_site['Error_Rate_Percent']}%"
        )

        st.write(
            f"Average performance score: "
            f"{worst_site['Avg_Performance_Score']}"
        )

        st.info(
            "Suggested action: Investigate the website's HTTP "
            "error records and check its server or page configuration."
        )

    else:
        st.success("No HTTP errors found in the dataset.")

st.divider()

# ── Section 8: Data Table ─────────────────────────────────────────────────────
st.subheader("📄 Website Performance Data Table")

display_cols = [
    "record_id", "timestamp", "website_url",
    "load_time_seconds", "server_response_time_ms",
    "uptime_percent", "http_status_code",
    "performance_score", "performance_category",
]
st.dataframe(df[display_cols], use_container_width=True, hide_index=True)
# ── Smart Performance Recommendations ──

st.divider()
st.title("💡 Smart Performance Recommendations")

st.markdown(
    "Automatically analyse website performance and suggest improvements."
)

recommendations = []

# Check website loading time
avg_load_time = df["load_time_seconds"].mean()

if avg_load_time > 3:
    recommendations.append(
        ("🚨 Slow Loading Time",
         f"Average loading time is {avg_load_time:.2f} seconds. "
         "Optimize images, reduce unnecessary scripts and improve caching.")
    )

# Check server response time
avg_response_time = df["server_response_time_ms"].mean()

if avg_response_time > 500:
    recommendations.append(
        ("⚠️ Slow Server Response",
         f"Average server response is {avg_response_time:.0f} ms. "
         "Investigate server performance and database queries.")
    )

# Check website uptime
avg_uptime = df["uptime_percent"].mean()

if avg_uptime < 99:
    recommendations.append(
        ("🚨 Low Website Uptime",
         f"Average uptime is {avg_uptime:.2f}%. "
         "Check server stability and downtime issues.")
    )

# Check HTTP errors
error_count = (df["http_status_code"] >= 400).sum()

if error_count > 0:
    recommendations.append(
        ("🔴 HTTP Errors Detected",
         f"{error_count} error records found. "
         "Check broken URLs (404) and server errors (500/503).")
    )

# Check performance score
avg_score = df["performance_score"].mean()

if avg_score < 70:
    recommendations.append(
        ("⚠️ Low Performance Score",
         f"Average performance score is {avg_score:.2f}. "
         "Review loading speed, server response and website resources.")
    )

# Display recommendations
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

