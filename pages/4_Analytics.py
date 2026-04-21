# pages/4_Analytics.py
#
# MODULE 8 — ANALYTICS DASHBOARD
#
# Displays M/M/c performance metrics and visual analytics for any
# simulation run stored in Supabase. Charts include:
#   1. Room utilisation rate per room
#   2. Lecturer load vs capacity
#   3. Schedule density heatmap (day x hour)
#   4. Conflict breakdown by type
#   5. Level scheduling completion
#   6. Department breakdown

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.database import get_supabase

if "user" not in st.session_state or st.session_state.user is None:
    st.warning("Please Login on the Home Page to access this module.")
    st.stop()

supabase = get_supabase()

st.set_page_config(
    page_title="Analytics | Timetable Engine",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Analytics Dashboard")
st.markdown(
    "Visual performance report for any simulation run. "
    "Select a run from the dropdown to load its analytics."
)
st.markdown("---")


# ─── Helper Functions ─────────────────────────────────────────────────────────
def load_past_runs():
    result = (
        supabase.table("simulation_runs")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return result.data if result.data else []

def load_run_results(run_id):
    result = (
        supabase.table("simulation_results")
        .select("*")
        .eq("run_id", run_id)
        .execute()
    )
    return pd.DataFrame(result.data) if result.data else pd.DataFrame()

def load_run_conflicts(run_id):
    result = (
        supabase.table("conflict_log")
        .select("*")
        .eq("run_id", run_id)
        .execute()
    )
    return pd.DataFrame(result.data) if result.data else pd.DataFrame()


# ─── Selection Logic ──────────────────────────────────────────────────────────
runs = load_past_runs()

if not runs:
    st.info("No simulation runs found in the database. Please run a simulation first.")
    st.stop()

# Format run options for the dropdown
run_options = {
    f"Run {r['created_at'][:19]} — {r['total_scheduled']}/{r['total_courses']} scheduled": r["id"]
    for r in runs
}

selected_run_label = st.selectbox(
    "Select Simulation Run to Analyse",
    list(run_options.keys())
)
selected_run_id = run_options[selected_run_label]
selected_run    = next(item for item in runs if item["id"] == selected_run_id)


# ─── High-Level M/M/c Metrics ────────────────────────────────────────────────
st.subheader("📈 Performance Metrics")
st.markdown(
    "These metrics describe how the Stochastic Multi-Server Queueing Model performed. "
    "They are derived from the simulation run and reflect the efficiency "
    "of the scheduling system itself."
)

total   = selected_run["total_courses"]
s_count = selected_run["total_scheduled"]
rate    = selected_run.get("utilization_rate", 0) or 0
dur     = selected_run.get("duration_seconds", 0) or 0
avg_retry = selected_run.get("avg_retry_cycles", 0) or 0

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Throughput Rate",
    f"{s_count/total*100:.1f}%" if total else "—",
    help="Percentage of courses that were successfully scheduled."
)
col2.metric(
    "Server Utilisation (ρ)",
    f"{rate*100:.1f}%",
    help=(
        "Percentage of total available room-hours that were used. "
        "In M/M/c terms, this is the system utilisation rate ρ."
    )
)
col3.metric(
    "Avg Retry Cycles (Wq)",
    f"{avg_retry:.2f}",
    help=(
        "Average number of conflict resolution attempts before a course "
        "was placed or declared overflow. Equivalent to average waiting "
        "time in the queueing model."
    )
)
col4.metric(
    "Run Duration",
    f"{dur:.3f}s",
    help="Total time taken to process all courses through the simulation."
)

st.markdown("---")


# ─── Data Visualisation ───────────────────────────────────────────────────────
df_res = load_run_results(selected_run_id)
df_conf = load_run_conflicts(selected_run_id)

if df_res.empty:
    st.warning("No result data available for this run.")
    st.stop()

sched_df = df_res[df_res["status"] == "SCHEDULED"]

tab_spatial, tab_temporal, tab_lecturer, tab_conflicts = st.tabs([
    "🏢 Spatial Analysis", "🕒 Temporal Analysis", "👨‍🏫 Lecturer Load", "⚠️ Conflict Analysis"
])

with tab_spatial:
    st.subheader("Room Occupancy & Efficiency")
    col_a, col_b = st.columns(2)
    
    # 1. Sessions per Room
    room_counts = sched_df["room_name"].value_counts().reset_index()
    room_counts.columns = ["Room", "Sessions"]
    fig1 = px.pie(
        room_counts, values="Sessions", names="Room", hole=0.4,
        title="Distribution of Sessions Across Service Nodes (Rooms)",
        color_discrete_sequence=px.colors.sequential.RdBu
    )
    col_a.plotly_chart(fig1, use_container_width=True)
    
    # 2. Dept Breakdown
    dept_counts = sched_df["department"].value_counts().reset_index()
    dept_counts.columns = ["Department", "Courses"]
    fig2 = px.bar(
        dept_counts, x="Department", y="Courses",
        title="Scheduled Courses per Department",
        color="Department", color_discrete_map={"IT": "#1e3a8a", "IS": "#3b82f6"}
    )
    col_b.plotly_chart(fig2, use_container_width=True)

with tab_temporal:
    st.subheader("Schedule Density Heatmap")
    st.markdown("Identifies the 'Peak Hours' where the system experiences the most demand.")
    
    # Process for Heatmap
    days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    hours_order = sorted(sched_df["start_time"].unique().tolist())
    
    heatmap_data = sched_df.groupby(["day", "start_time"]).size().reset_index(name="count")
    pivot = heatmap_data.pivot(index="start_time", columns="day", values="count").fillna(0)
    
    # Reindex to ensure order
    pivot = pivot.reindex(columns=[d for d in days_order if d in pivot.columns])
    
    fig_h = px.imshow(
        pivot, text_auto=True, color_continuous_scale="Blues",
        labels=dict(x="Day of Week", y="Start Hour (24h)", color="Classes"),
        title="System Load Intensity (Day x Hour)"
    )
    st.plotly_chart(fig_h, use_container_width=True)

with tab_lecturer:
    st.subheader("Lecturer Workload Distribution")
    lect_workload = sched_df.groupby("lecturer_name")["credit_units"].sum().reset_index()
    lect_workload.columns = ["Lecturer", "Total Credit Hours"]
    
    fig_l = px.bar(
        lect_workload.sort_values("Total Credit Hours", ascending=False),
        x="Total Credit Hours", y="Lecturer", orientation="h",
        title="Active Teaching Load per Faculty Member",
        color="Total Credit Hours", color_continuous_scale="Viridis"
    )
    st.plotly_chart(fig_l, use_container_width=True)

with tab_conflicts:
    st.subheader("Conflict & Overflow Analysis")
    if df_conf.empty:
        st.success("✅ Zero Conflicts: This run was 100% efficient.")
    else:
        col_c1, col_c2 = st.columns([1, 2])
        
        # Conflict Type Breakdown
        conf_types = df_conf["conflict_type"].value_counts().reset_index()
        conf_types.columns = ["Type", "Occurrences"]
        
        fig_c = px.pie(
            conf_types, values="Occurrences", names="Type",
            title="Reason for Queue Overflow (Unscheduled Courses)",
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        col_c1.plotly_chart(fig_c, use_container_width=True)
        
        # Conflict Table
        col_c2.markdown("**Detailed Conflict Log**")
        col_c2.dataframe(
            df_conf[["course_code", "conflict_type", "description"]],
            use_container_width=True, hide_index=True
        )

st.divider()
st.caption("FCOM Analytics Module | Based on Stochastic M/M/c Queueing Theory")