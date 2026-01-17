import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
import numpy as np

# -------------------------------------------------------
# Page configuration
# -------------------------------------------------------

st.set_page_config(
    page_title="UIDAI Operational Decision Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown(
    """
    <style>
    html, body, [class*="css"] {
        font-size: 16px;
    }
    h1 { font-size: 2.3rem; }
    h2 { font-size: 1.7rem; }
    h3 { font-size: 1.35rem; }

    [data-testid="metric-container"] {
        padding: 14px 10px;
        border-radius: 12px;
        background-color: rgba(255,255,255,0.04);
    }
    </style>
    """,
    unsafe_allow_html=True
)

# -------------------------------------------------------
# Load data
# -------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

@st.cache_data
def load_data():
    monthly = pd.read_csv(OUTPUT_DIR / "district_monthly_signals.csv")
    summary = pd.read_csv(OUTPUT_DIR / "district_summary.csv")
    priority = pd.read_csv(OUTPUT_DIR / "priority_districts_uidai.csv")
    monthly["year_month"] = monthly["year_month"].astype(str)
    return monthly, summary, priority

monthly_df, summary_df, priority_df = load_data()

# -------------------------------------------------------
# Sidebar selection (ALL states & districts shown)
# -------------------------------------------------------

st.sidebar.title("🗺 District Selection")

states = sorted(monthly_df["state"].unique())

default_state = (
    summary_df.groupby("state")
    .agg(avg_stress=("avg_stress_intensity", "mean"),
         n_districts=("district", "nunique"))
    .sort_values(["avg_stress", "n_districts"], ascending=False)
    .index[0]
)

selected_state = st.sidebar.selectbox(
    "State",
    states,
    index=states.index(default_state)
)

districts = sorted(
    monthly_df[monthly_df["state"] == selected_state]["district"].unique()
)

state_summary = summary_df[summary_df["state"] == selected_state]
default_district = (
    state_summary
    .sort_values(["avg_stress_intensity", "max_overload_persistence"],
                 ascending=False)
    .iloc[0]["district"]
)

selected_district = st.sidebar.selectbox(
    "District",
    districts,
    index=districts.index(default_district)
)

# -------------------------------------------------------
# Filter data
# -------------------------------------------------------

district_monthly = monthly_df[
    (monthly_df["state"] == selected_state) &
    (monthly_df["district"] == selected_district)
]

district_summary_df = summary_df[
    (summary_df["state"] == selected_state) &
    (summary_df["district"] == selected_district)
]

if district_summary_df.empty or district_summary_df.iloc[0]["observed_months"] < 3:
    st.warning("⚠️ Insufficient data to generate reliable signals.")
    st.stop()

district_summary = district_summary_df.iloc[0]

# -------------------------------------------------------
# Header
# -------------------------------------------------------

st.title("UIDAI Operational Decision Dashboard")
st.caption(f"Viewing **{selected_district.title()}**, {selected_state.title()}")

st.markdown(
    """
    This dashboard highlights **district-level operational stress patterns**
    to support early intervention, capacity planning, and policy prioritisation.
    """
)

st.divider()

# -------------------------------------------------------
# Top metrics
# -------------------------------------------------------

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Operational Regime", district_summary["dominant_regime"])
c2.metric("Stress Persistence (6 Months)", f"{district_summary['max_overload_persistence']:.2f}")
c3.metric("Stress Intensity (Avg)", f"{district_summary['avg_stress_intensity']:.2f}")
c4.metric("Early Warning Months", int(district_summary["total_warning_months"]))

confidence = (
    "High" if district_summary["observed_months"] >= 9
    else "Moderate" if district_summary["observed_months"] >= 6
    else "Low"
)
c5.metric("Signal Confidence", confidence)

st.caption(
    "**Early Warning Months** indicate months where maintenance pressure rose "
    "alongside weakening enrolment signals, often preceding sustained stress."
)

st.divider()

# -------------------------------------------------------
# Operational signals over time
# -------------------------------------------------------

st.subheader("📈 Operational Signals Over Time")

col1, col2 = st.columns(2)

fig_upr = px.line(
    district_monthly, x="year_month", y="update_pressure_ratio",
    markers=True, title="Update Pressure Ratio (UPR)"
)
fig_upr.update_layout(template="plotly_white")
col1.plotly_chart(fig_upr, use_container_width=True)

fig_ms = px.line(
    district_monthly, x="year_month", y="maintenance_share",
    markers=True, title="Maintenance Share"
)
fig_ms.update_layout(template="plotly_white")
col2.plotly_chart(fig_ms, use_container_width=True)

st.divider()

# -------------------------------------------------------
# Operational lifecycle
# -------------------------------------------------------

st.subheader("🔁 Operational Lifecycle")

fig_lifecycle = px.scatter(
    district_monthly,
    x="year_month",
    y="log_activity",
    color="operational_regime",
    size="maintenance_share",
    title="Activity Scale vs Operational Regime"
)
fig_lifecycle.update_layout(template="plotly_white")
st.plotly_chart(fig_lifecycle, use_container_width=True)

st.divider()

# -------------------------------------------------------
# Stress decomposition
# -------------------------------------------------------

st.subheader("🧠 Stress Decomposition")

fig_decomp = px.scatter(
    district_monthly,
    x="maintenance_share",
    y="enrolment_growth_1m",
    color="stress_intensity",
    title="Maintenance Share vs Growth vs Stress Intensity"
)
fig_decomp.update_layout(template="plotly_white")
st.plotly_chart(fig_decomp, use_container_width=True)

st.divider()

# -------------------------------------------------------
# State-level comparison
# -------------------------------------------------------

st.subheader("🏛 State-Level Comparison")

state_df = summary_df[summary_df["state"] == selected_state]

fig_state = px.scatter(
    state_df,
    x="avg_maintenance_share",
    y="avg_stress_intensity",
    size="observed_months",
    color="policy_action",
    hover_name="district",
    title="Districts in State: Maintenance vs Stress"
)
fig_state.update_layout(template="plotly_white")
st.plotly_chart(fig_state, use_container_width=True)

st.divider()

# -------------------------------------------------------
# District ranking within state
# -------------------------------------------------------

st.subheader("📊 District Ranking within State")

rank_df = (
    state_df
    .sort_values(
        ["avg_stress_intensity", "max_overload_persistence"],
        ascending=False
    )
    .reset_index(drop=True)
)

rank_df["Rank"] = rank_df.index + 1

st.dataframe(
    rank_df[
        ["Rank", "district", "policy_action",
         "avg_stress_intensity", "max_overload_persistence"]
    ],
    use_container_width=True,
    hide_index=True
)

st.divider()

# -------------------------------------------------------
# Metric glossary
# -------------------------------------------------------

with st.expander("ℹ️ Understanding the metrics"):
    st.markdown("""
    **Update Pressure Ratio (UPR)**: Updates per enrolment.  
    **Maintenance Share**: Share of updates in total activity.  
    **Stress Persistence**: Fraction of recent months under overload.  
    **Stress Intensity**: Severity-weighted persistence measure.  
    **Early Warning Months**: Months showing rising maintenance pressure
    before sustained stress.
    """)

st.divider()

# -------------------------------------------------------
# National priority districts
# -------------------------------------------------------

st.subheader("🚨 National Priority Districts")

st.dataframe(priority_df, use_container_width=True, hide_index=True)

st.caption("UIDAI Data Hackathon 2026 · Operational Analytics Framework")
