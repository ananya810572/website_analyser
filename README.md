# Website Performance Analyzer

A Python-based interactive dashboard for exploring and analysing website performance data.

---

## Project Overview

Website Performance Analyzer reads a sample Excel dataset containing website performance records and presents the data through metrics, charts, and tables via a Streamlit dashboard.

---

## Features

- **Key Performance Metrics** — Total records, average load time, average server response time, average uptime
- **Performance Category Distribution** — Donut chart showing Good / Needs Improvement / Poor split
- **Load Time Comparison** — Horizontal bar chart comparing average load time across all tracked websites
- **HTTP Status Code Distribution** — Bar chart of all HTTP status code counts
- **HTTP Status Code Intelligence** — Grouped metrics (2xx / 3xx / 4xx / 5xx) with error investigation and daily trend chart
- **Website Health Ranking** — Per-website table with error count, error rate, and performance score
- **Smart Health Alert** — Automatically highlights the highest-risk website
- **Performance Data Table** — Full interactive, scrollable dataset
- **Smart Recommendations** — Rule-based suggestions for detected performance issues

---

## Technologies

| Library | Purpose |
|---|---|
| Python | Programming language |
| Streamlit | Web dashboard framework |
| Pandas | Data loading and processing |
| Plotly Express | Interactive charts |
| openpyxl | Excel file reading support |

---

## Project Files

| File | Purpose |
|---|---|
| `app.py` | Main application code |
| `requirements.txt` | Python dependencies |
| `website_performance_sample_dataset.xlsx` | Sample dataset (120 records) |
| `PROJECT_DOCUMENTATION.md` | Complete project development documentation |
| `PROJECT_FILE_GUIDE.md` | Guide explaining every project file |
| `Project Stages/` | 8-stage development documentation |

---

## Dataset

The Excel dataset contains 120 simulated records for 10 websites, with these columns:

`record_id` · `timestamp` · `website_url` · `load_time_seconds` · `server_response_time_ms` · `uptime_percent` · `http_status_code` · `page_size_mb` · `requests_count` · `performance_score` · `performance_category`

---

## How to Run

**1. Install dependencies:**
```bash
pip install -r requirements.txt
```

**2. Launch the application:**
```bash
streamlit run app.py
```

**3. Open in browser:**
```
http://localhost:8501
```

---

## Project Status

Completed as an academic demonstration using sample website performance data.
