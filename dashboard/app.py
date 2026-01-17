# UIDAI Operational Decision Dashboard
# District-level operational monitoring for administrative decision-making

import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# -------------------------------------------------------
# Page configuration & readability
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
        font-size: 17px;
    }
    h1 { font-size: 2.4rem; }
    h2 { font-size: 1.8rem; }
    h3 { font-size: 1.4rem; }

    [data-testid="metric-container"] {
        padding: 16px 12px;
        border-radius: 12px;
        background-color: rgba(255,255,255,0.05);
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
# Sidebar selection
# -------------------------------------------------------

st.sidebar.title("🗺 District Selection")

states = sorted(monthly_df["state"].unique())

default_state = (
    summary_df.groupby("state")
    .agg(avg_stress=("avg_stress_intensity", "mean"))
    .sort_values("avg_stress", ascending=False)
    .index[0]
)

selected_state = st.sidebar.selectbox(
    "State", states, index=states.index(default_state)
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
    "District", districts, index=districts.index(default_district)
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
    st.warning("⚠️ Insufficient data to infer reliable trends.")
    st.stop()

district_summary = district_summary_df.iloc[0]

# -------------------------------------------------------
# Helper card
# -------------------------------------------------------

def text_card(title, value):
    st.caption(title)
    st.markdown(
        f"""
        <div style="
            padding: 16px;
            border-radius: 12px;
            background-color: rgba(255,255,255,0.06);
            font-size: 19px;
            font-weight: 600;
            line-height: 1.45;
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
st.caption(f"District: **{selected_district.title()}**, {selected_state.title()}")

st.markdown(
    """
    This dashboard translates Aadhaar enrolment and update activity
    into **actionable operational signals** for district-level decision-making.
    """
)

st.divider()

# -------------------------------------------------------
# Top metrics
# -------------------------------------------------------

c1, c2, c3, c4, c5 = st.columns(5)

with c1:
    text_card("Operational Regime", district_summary["dominant_regime"])

with c2:
    st.metric("Stress Persistence (6 Months)", f"{district_summary['max_overload_persistence']:.2f}")

with c3:
    st.metric("Stress Intensity (Average)", f"{district_summary['avg_stress_intensity']:.2f}")

with c4:
    st.metric("Early Warning Months", int(district_summary["total_warning_months"]))

confidence = (
    "High" if district_summary["observed_months"] >= 9
    else "Moderate" if district_summary["observed_months"] >= 6
    else "Low"
)

with c5:
    text_card("Signal Confidence", confidence)

st.divider()

# -------------------------------------------------------
# Operational signals over time
# -------------------------------------------------------

st.subheader("📈 Operational Signals Over Time")
col1, col2 = st.columns(2)

# ---- UPR ----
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
    fillcolor="#d62728",
    opacity=0.10,
    line_width=0,
    annotation_text="High pressure zone",
    annotation_position="top left"
)

latest = district_monthly.iloc[-1]
fig_upr.add_scatter(
    x=[latest["year_month"]],
    y=[latest["update_pressure_ratio"]],
    mode="markers",
    marker=dict(size=14, color="gold"),
    name="Latest"
)

fig_upr.update_layout(
    template="plotly_white",
    font=dict(size=15),
    title_font_size=18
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

fig_ms.update_layout(
    template="plotly_white",
    font=dict(size=15),
    title_font_size=18
)

col2.plotly_chart(fig_ms, use_container_width=True)

st.divider()

# -------------------------------------------------------
# Operational lifecycle
# -------------------------------------------------------

REGIME_COLORS = {
    "Maintenance Overload": "#d62728",
    "Maintenance-Dominant (Low Volume)": "#ff7f0e",
    "Expansion": "#1f77b4",
    "Access Deficit": "#7f7f7f"
}

st.subheader("🔁 Operational Lifecycle")

fig_lifecycle = px.scatter(
    district_monthly,
    x="year_month",
    y="log_activity",
    color="operational_regime",
    size="maintenance_share",
    color_discrete_map=REGIME_COLORS,
    title="Activity Scale vs Operational Regime"
)

fig_lifecycle.update_layout(
    template="plotly_white",
    font=dict(size=15),
    title_font_size=18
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
    color_continuous_scale=[
        "#efff16",
        "#00ffc8",
        "#5613f3",
        "#ff7113",
        "#990404"],
    title="Lifecycle Position vs Growth vs Stress Intensity"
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
    font=dict(size=15),
    title_font_size=18
)

st.plotly_chart(fig_decomp, use_container_width=True)

st.divider()

# -------------------------------------------------------
# Recent Change Summary
# -------------------------------------------------------

st.subheader("🧾 Recent Change Summary")

recent = district_monthly.tail(6)
earlier = district_monthly.iloc[-12:-6] if len(district_monthly) >= 12 else None

trend_text = "No material change detected"
trend_explanation = (
    "Operational indicators have remained broadly stable over recent months, "
    "with no clear directional shift in stress levels."
)

if earlier is not None and not earlier.empty:
    recent_mean = recent["stress_intensity"].mean()
    earlier_mean = earlier["stress_intensity"].mean()

    if recent_mean > earlier_mean:
        trend_text = "Worsening"
        trend_explanation = (
            "Recent months show a gradual increase in operational stress, "
            "driven by rising maintenance dominance relative to enrolment activity."
        )
    elif recent_mean < earlier_mean:
        trend_text = "Improving"
        trend_explanation = (
            "Operational stress has eased in recent months, with maintenance pressure "
            "reducing relative to overall activity."
        )

# Stress type interpretation
if district_summary["max_overload_persistence"] >= 0.8:
    stress_type = "Structural"
    stress_explanation = (
        "Stress appears structural in nature, reflecting sustained maintenance overload "
        "over an extended period rather than short-term fluctuations."
    )
elif district_summary["max_overload_persistence"] >= 0.3:
    stress_type = "Cyclical"
    stress_explanation = (
        "Stress follows a cyclical pattern, with intermittent overload phases rather "
        "than continuous pressure."
    )
else:
    stress_type = "Transient"
    stress_explanation = (
        "Observed stress is largely transient, suggesting short-lived pressure rather "
        "than persistent operational strain."
    )

st.markdown(
    f"""
    **Recent Trend:** {trend_text}  
    {trend_explanation}

    **Stress Type:** {stress_type}  
    {stress_explanation}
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
    color_discrete_map={
        "Immediate Intervention": "#d62728",
        "Monitor Closely": "#ff7f0e",
        "Stable": "#2ca02c"
    },
    hover_name="district",
    title="Districts in State: Maintenance vs Stress"
)

fig_state.update_layout(
    template="plotly_white",
    font=dict(size=15),
    title_font_size=18
)

st.plotly_chart(fig_state, use_container_width=True)

st.divider()

# -------------------------------------------------------
# District ranking within state
# -------------------------------------------------------

st.subheader("📊 District Ranking within State")

rank_df = (
    state_df
    .sort_values(["avg_stress_intensity", "max_overload_persistence"],
                 ascending=False)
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
    st.markdown(
        """
        **Update Pressure Ratio (UPR)**  
        Ratio of update requests to new enrolments in a district.
        Higher values indicate that operational capacity is increasingly
        used for maintaining existing Aadhaar records rather than onboarding
        new residents.

        **Maintenance Share**  
        Share of total Aadhaar activity coming from updates instead of enrolments.
        A high maintenance share reflects a mature or ageing operational lifecycle
        where update demand dominates.

        **Stress Persistence (6 Months)**  
        Fraction of recent months during which the district remained in a
        maintenance-overload regime. Values closer to 1 indicate sustained,
        structural pressure rather than temporary spikes.

        **Stress Intensity**  
        Combined measure capturing both how dominant maintenance activity is
        and how persistent that dominance has been over time. Higher values
        indicate more severe operational stress.

        **Early Warning Months**  
        Months in which rising maintenance pressure coincided with weakening
        or stagnant enrolment activity. These often precede sustained overload
        and act as advance warning signals.

        **Signal Confidence**  
        Indicates the reliability of the displayed signals based on the number
        of months of observed data available for the district.
        """
    )


st.divider()

# -------------------------------------------------------
# National priority districts
# -------------------------------------------------------

st.subheader("🚨 National Priority Districts")

st.dataframe(priority_df, use_container_width=True, hide_index=True)

st.caption("UIDAI Data Hackathon 2026 · Operational Analytics Framework")
