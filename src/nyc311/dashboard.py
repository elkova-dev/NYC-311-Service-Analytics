"""Local Streamlit overview. Install optional dashboard dependencies first."""

from pathlib import Path
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

from nyc311.config import DEFAULT_DB

st.set_page_config(page_title="NYC 311 | Service Request Analytics", page_icon="📊", layout="wide")
st.title("NYC 311 | Service Request Analytics")
st.caption("Public NYC service-request data • Exploratory analytics, not official city SLA reporting")

st.sidebar.header("Data")
db_path = Path(st.sidebar.text_input("SQLite database", str(DEFAULT_DB))).expanduser()
if not db_path.is_file():
    st.info("No data yet. Run `python -m nyc311 download` and reopen the dashboard.")
    st.stop()

@st.cache_data(show_spinner="Reading local SQLite database...")
def load_data(path: str, modified_ns: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    with sqlite3.connect(path) as conn:
        requests = pd.read_sql_query("""
            SELECT unique_key, substr(created_at, 1, 10) AS request_date,
                   borough, agency, problem, status, is_closed,
                   valid_closure, closure_hours, quality_flags
            FROM requests
        """, conn)
        runs = pd.read_sql_query("""
            SELECT run_id, start_date, end_date_exclusive, source_count,
                   rows_received, status, finished_utc
            FROM import_runs ORDER BY run_id DESC
        """, conn)
    return requests, runs

try:
    df, runs = load_data(str(db_path), db_path.stat().st_mtime_ns)
except (sqlite3.DatabaseError, OSError) as exc:
    st.error(f"Cannot open database: {exc}")
    st.stop()

latest_runs = runs.drop_duplicates(subset=["start_date", "end_date_exclusive"], keep="first")
if not latest_runs.empty and (latest_runs["status"] != "complete").any():
    st.warning("One or more downloads are incomplete. Data may be partial. Rerun the affected date range before publishing results.")
if df.empty:
    st.warning("The database contains no requests. Download a date range first.")
    st.stop()

st.sidebar.caption(f"Database: {len(df):,} requests")
borough = st.sidebar.multiselect("Borough", sorted(df["borough"].dropna().unique().tolist()))
problems = st.sidebar.multiselect("Problem type", sorted(df["problem"].dropna().unique().tolist()))
agencies = st.sidebar.multiselect("Agency", sorted(df["agency"].dropna().unique().tolist()))
if borough:
    df = df[df["borough"].isin(borough)]
if problems:
    df = df[df["problem"].isin(problems)]
if agencies:
    df = df[df["agency"].isin(agencies)]

valid = df[df["valid_closure"] == 1]
a, b, c, d = st.columns(4)
a.metric("Requests", f"{len(df):,}")
b.metric("Closed", f"{int(df['is_closed'].sum()):,}")
c.metric("Valid closure times", f"{len(valid):,}")
d.metric("Median closure", f"{valid['closure_hours'].median():,.1f} h" if not valid.empty else "N/A")
st.caption("Median includes only administratively Closed requests with valid non-negative timestamps. No official SLA is inferred.")

left, right = st.columns(2)
with left:
    st.subheader("Daily request volume")
    daily = df.groupby("request_date", dropna=True).size().reset_index(name="requests")
    daily = daily.sort_values("request_date")
    st.plotly_chart(px.line(daily, x="request_date", y="requests", markers=True,
                            labels={"request_date": "Created date", "requests": "Requests"}),
                    use_container_width=True)
with right:
    st.subheader("Most common problems")
    common = df["problem"].value_counts().head(10).rename_axis("problem").reset_index(name="requests")
    st.plotly_chart(px.bar(common.sort_values("requests"), x="requests", y="problem", orientation="h"),
                    use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Requests by borough")
    bc = df["borough"].value_counts().rename_axis("borough").reset_index(name="requests")
    st.plotly_chart(px.bar(bc, x="borough", y="requests"), use_container_width=True)
with right:
    st.subheader("Closure time by problem")
    # A minimum of 20 valid closures avoids highlighting unstable small groups.
    grouped = valid.groupby("problem").agg(
        median_hours=("closure_hours", "median"), n=("closure_hours", "size")
    ).reset_index()
    grouped = grouped[grouped["n"] >= 20].sort_values("n", ascending=False).head(10)
    if grouped.empty:
        st.info("At least 20 valid closed cases per problem are required for this chart.")
    else:
        st.plotly_chart(px.bar(grouped.sort_values("median_hours"), x="median_hours", y="problem",
                               orientation="h", hover_data=["n"],
                               labels={"median_hours": "Median closure (hours)"}),
                        use_container_width=True)

with st.expander("Data quality and import provenance"):
    st.write("Issues are counted by record, not deduplicated across individual flags.")
    bad = df[df["quality_flags"].fillna("") != ""]
    st.metric("Records with at least one quality flag", f"{len(bad):,}")
    if not bad.empty:
        issues = bad["quality_flags"].str.split(";").explode().value_counts().reset_index()
        issues.columns = ["issue", "records"]
        st.dataframe(issues, use_container_width=True, hide_index=True)
    st.write("Import history")
    st.dataframe(runs, use_container_width=True, hide_index=True)

st.divider()
st.caption("Source: NYC Open Data 311 Service Requests from 2020 to Present (erm2-nwe9). "
           "A request represents a service-request record, not a unique resident. "
           "Comparisons by borough are raw counts and are not population-adjusted. "
           "Closure may occur after the selected created-date period.")
