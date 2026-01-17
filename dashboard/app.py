# UIDAI Operational Decision Dashboard
# District-level operational monitoring for administrative decision-making
# Focus: stress, persistence, transitions, and actionability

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
    layout="wide"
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
# Sidebar: geographic selection
# -------------------------------------------------------

st.sidebar.title("🗺 District Selection")

states = sorted(monthly_df["state"].unique())
selected_state = st.sidebar.selectbox("State", states)

districts = sorted(
    monthly_df[monthly_df["state"] == selected_state]["district"].unique()
)
selected_district = st.sidebar.selectbox("District", districts)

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
        "Available data is too sparse to generate reliable trends or "
        "policy recommendations."
    )
    st.stop()

district_summary = district_summary_df.iloc[0]

# -------------------------------------------------------
# Helper: clean text cards
# -------------------------------------------------------

def text_card(title, value):
    st.caption(title)
    st.markdown(
        f"""
        <div style="
            padding: 14px 16px;
            border-radius: 12px;
            background-color: rgba(255,255,255,0.06);
            font-size: 20px;
            font-weight: 600;
            line-height: 1.35;
        ">
            {value}
        </div>
        """,
        unsafe_allow_html=True
    )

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
# Top decision cards
# -------------------------------------------------------

c1, c2, c3, c4, c5 = st.columns(5)

with c1:
    text_card("Operational Regime", district_summary["dominant_regime"])

with c2:
    st.metric(
        "Stress Persistence (6 Months)",
        f"{district_summary['max_overload_persistence']:.2f}"
    )

with c3:
    st.metric(
        "Stress Intensity (Avg)",
        f"{district_summary['avg_stress_intensity']:.2f}"
    )

with c4:
    st.metric(
        "Early Warning Months",
        int(district_summary["total_warning_months"])
    )

# Confidence badge
with c5:
    months = district_summary["observed_months"]
    if months >= 9:
        confidence = "High"
    elif months >= 6:
        confidence = "Moderate"
    else:
        confidence = "Low"
    text_card("Signal Confidence", confidence)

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

latest = district_monthly.iloc[-1]
fig_upr.add_scatter(
    x=[latest["year_month"]],
    y=[latest["update_pressure_ratio"]],
    mode="markers",
    marker=dict(size=14, color="orange"),
    name="Latest"
)

fig_upr.update_traces(line=dict(width=2), marker=dict(size=6))
fig_upr.update_layout(
    template="plotly_white",
    yaxis_title="Update Pressure Ratio",
    margin=dict(l=20, r=20, t=60, b=20)
)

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
fig_ms.update_layout(
    template="plotly_white",
    yaxis_title="Maintenance Share",
    margin=dict(l=20, r=20, t=60, b=20)
)

col2.plotly_chart(fig_ms, use_container_width=True)

st.divider()

# -------------------------------------------------------
# Operational lifecycle
# -------------------------------------------------------

st.subheader("🔁 Operational Lifecycle")

color_map = {
    "Maintenance Overload": "#d62728",
    "Maintenance-Dominant (Low Volume)": "#ff7f0e",
    "Expansion": "#1f77b4",
    "Access Deficit": "#7f7f7f"
}

fig_lifecycle = px.scatter(
    district_monthly,
    x="year_month",
    y="log_activity",
    color="operational_regime",
    size="maintenance_share",
    color_discrete_map=color_map,
    title="Activity Scale vs Operational Regime",
    labels={"log_activity": "Log Total Activity"}
)

fig_lifecycle.update_layout(
    template="plotly_white",
    margin=dict(l=20, r=20, t=60, b=20)
)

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
    color_continuous_scale="Viridis",
    title="Lifecycle Position vs Growth vs Stress Intensity",
    labels={
        "maintenance_share": "Maintenance Share",
        "enrolment_growth_1m": "Enrolment Growth (MoM)",
        "stress_intensity": "Stress Intensity"
    }
)

fig_decomp.add_hline(
    y=0,
    line_dash="dash",
    line_color="gray",
    annotation_text="Zero enrolment growth",
    annotation_position="bottom right"
)

fig_decomp.update_layout(
    template="plotly_white",
    margin=dict(l=20, r=20, t=60, b=20)
)

st.plotly_chart(fig_decomp, use_container_width=True)

st.divider()

# -------------------------------------------------------
# Trend + stress type summary 
# -------------------------------------------------------

st.subheader("🧾 Recent Change Summary")

recent = district_monthly.tail(6)
earlier = district_monthly.iloc[-12:-6] if len(district_monthly) >= 12 else None

trend_text = "Stable"
if earlier is not None:
    if recent["stress_intensity"].mean() > earlier["stress_intensity"].mean():
        trend_text = "Worsening"
    elif recent["stress_intensity"].mean() < earlier["stress_intensity"].mean():
        trend_text = "Improving"

if district_summary["max_overload_persistence"] >= 0.8:
    stress_type = "Structural"
elif district_summary["max_overload_persistence"] >= 0.3:
    stress_type = "Cyclical"
else:
    stress_type = "Transient"

st.markdown(
    f"""
    **Recent Trend:** {trend_text}  
    **Stress Type:** {stress_type}

    In recent months, update pressure and maintenance dominance have
    {'increased' if trend_text == 'Worsening' else 'stabilised or reduced'},
    shaping the current operational regime.
    """
)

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
    title="Districts in State: Maintenance vs Stress Intensity"
)

fig_state.update_layout(
    template="plotly_white",
    margin=dict(l=20, r=20, t=60, b=20)
)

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
        [
            "Rank",
            "district",
            "policy_action",
            "avg_stress_intensity",
            "max_overload_persistence"
        ]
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
    **Update Pressure Ratio (UPR)**  
    Ratio of updates to new enrolments. Higher values indicate
    maintenance-heavy operations.

    **Maintenance Share**  
    Share of total activity coming from updates rather than enrolments.

    **Stress Persistence (6 Months)**  
    Fraction of recent months where the district remained in
    maintenance overload.

    **Stress Intensity**  
    Combined measure reflecting both how persistent and how severe
    maintenance dominance is.

    **Signal Confidence**  
    Indicates reliability of signals based on months of observed data.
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

st.divider()

st.caption("UIDAI Data Hackathon 2026 · Operational Analytics Framework")
