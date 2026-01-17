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

    /* Metric spacing */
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
# Paths & cached data loading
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
# Sidebar: geographic selection (ALL STATES SHOWN)
# -------------------------------------------------------

st.sidebar.title("🗺 District Selection")

states = sorted(monthly_df["state"].unique())

# ----DEFAULT STATE ----
default_state = (
    summary_df
    .groupby("state")
    .agg(
        avg_stress=("avg_stress_intensity", "mean"),
        n_districts=("district", "nunique")
    )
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

# ---- SMART DEFAULT DISTRICT (highest stress within selected state) ----
state_summary = summary_df[summary_df["state"] == selected_state]
default_district = state_summary.sort_values(
    ["avg_stress_intensity", "max_overload_persistence"],
    ascending=False
).iloc[0]["district"]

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
].copy()

district_summary_df = summary_df[
    (summary_df["state"] == selected_state) &
    (summary_df["district"] == selected_district)
]

# -------------------------------------------------------
# Guardrail: insufficient signal
# -------------------------------------------------------

if district_summary_df.empty or district_summary_df.iloc[0]["observed_months"] < 3:
    st.title("UIDAI Operational Decision Dashboard")
    st.warning(
        "⚠️ Insufficient operational signal for this district.\n\n"
        "Available data is too sparse to generate reliable trends "
        "or policy recommendations."
    )
    st.stop()

district_summary = district_summary_df.iloc[0]

# -------------------------------------------------------
# Header
# -------------------------------------------------------

st.title("UIDAI Operational Decision Dashboard")

st.caption(
    f"Viewing operational signals for **{selected_district.title()}**, "
    f"{selected_state.title()}"
)

st.markdown(
    """
    This dashboard summarises **district-level operational conditions**
    using enrolment and update activity patterns.
    It is designed to help administrators **identify stress early,
    distinguish temporary pressure from chronic overload,
    and prioritise action confidently**.
    """
)

st.divider()

# -------------------------------------------------------
# Top decision metrics
# -------------------------------------------------------

c1, c2, c3, c4, c5 = st.columns(5)

with c1:
    st.metric("Operational Regime", district_summary["dominant_regime"])

with c2:
    st.metric(
        "Stress Persistence (6 Months)",
        f"{district_summary['max_overload_persistence']:.2f}"
    )

with c3:
    st.metric(
        "Stress Intensity (Average)",
        f"{district_summary['avg_stress_intensity']:.2f}"
    )

with c4:
    st.metric(
        "Early Warning Months",
        int(district_summary["total_warning_months"])
    )

with c5:
    months = district_summary["observed_months"]
    confidence = "High" if months >= 9 else "Moderate" if months >= 6 else "Low"
    st.metric("Signal Confidence", confidence)

st.caption(
    "**Early Warning Months** indicate how many recent months showed "
    "rising maintenance pressure alongside weakening enrolment signals, "
    "often preceding sustained stress."
)

st.divider()

# -------------------------------------------------------
# Operational signals over time
# -------------------------------------------------------

st.subheader("📈 Operational Signals Over Time")

col1, col2 = st.columns(2)

# ---- Update Pressure Ratio ----
fig_upr = px.line(
    district_monthly,
    x="year_month",
    y="update_pressure_ratio",
    markers=True,
    title="Update Pressure Ratio (UPR)"
)

upr_q75 = district_monthly["update_pressure_ratio"].quantile(0.75)
fig_upr.add_hrect(
    y0=upr_q75,
    y1=district_monthly["update_pressure_ratio"].max(),
    fillcolor="red",
    opacity=0.08,
    line_width=0,
    annotation_text="High pressure zone",
    annotation_position="top left"
)

fig_upr.update_traces(line=dict(width=2), marker=dict(size=6))
fig_upr.update_layout(template="plotly_white")

col1.plotly_chart(fig_upr, use_container_width=True)

# ---- Maintenance Share ----
fig_ms = px.line(
    district_monthly,
    x="year_month",
    y="maintenance_share",
    markers=True,
    title="Maintenance Share"
)

fig_ms.update_traces(line=dict(width=2), marker=dict(size=6))
fig_ms.update_layout(template="plotly_white")

col2.plotly_chart(fig_ms, use_container_width=True)

st.divider()

# -------------------------------------------------------
# Metric glossary
# -------------------------------------------------------

with st.expander("ℹ️ Understanding the metrics"):
    st.markdown("""
    **Update Pressure Ratio (UPR)**  
    Ratio of updates to new enrolments. Higher values indicate
    maintenance-heavy operations.

    **Maintenance Share**  
    Proportion of total activity coming from updates rather than enrolments.

    **Stress Persistence (6 Months)**  
    Fraction of recent months in which the district remained in
    maintenance overload.

    **Stress Intensity**  
    A combined measure reflecting both the persistence and severity
    of maintenance dominance.

    **Early Warning Months**  
    Months where rising maintenance pressure coincides with
    weakening enrolment signals, often preceding sustained stress.

    **Signal Confidence**  
    Reliability of signals based on the number of observed months.
    """)

st.divider()

# -------------------------------------------------------
# National priority districts
# -------------------------------------------------------

st.subheader("🚨 National Priority Districts")

st.caption(
    "Districts requiring immediate capacity augmentation based on "
    "persistent overload and high stress intensity."
)

st.dataframe(
    priority_df,
    use_container_width=True,
    hide_index=True
)

st.caption("UIDAI Data Hackathon 2026 · Operational Analytics Framework")
