"""
UIDAI Operational Analytics - District-Level Model

Purpose:
Generate decision-ready, district-month operational signals
for use in the UIDAI Operational Decision Dashboard.

"""

import pandas as pd
import numpy as np
from pathlib import Path
import os

# -------------------------------------------------------------------
# Paths
# -------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "cleaned"
OUTPUT_DIR = BASE_DIR / "outputs"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# -------------------------------------------------------------------
# Load cleaned datasets
# -------------------------------------------------------------------

enr = pd.read_csv(DATA_DIR / "aadhaar_enrolment_cleaned.csv")
bio = pd.read_csv(DATA_DIR / "aadhaar_biometric_updates_cleaned.csv")
demo = pd.read_csv(DATA_DIR / "aadhaar_demographic_updates_cleaned.csv")

# -------------------------------------------------------------------
# Construct total activity measures
# -------------------------------------------------------------------
# We intentionally aggregate first and remove age splits,
# since operational load does not depend on age composition.

enr["total_enrolments"] = (
    enr["age_0_5"].fillna(0)
    + enr["age_5_17"].fillna(0)
    + enr["age_18_greater"].fillna(0)
)
enr = enr.drop(columns=["age_0_5", "age_5_17", "age_18_greater"])

bio["total_bio_updates"] = (
    bio["bio_age_5_17"].fillna(0)
    + bio["bio_age_17_"].fillna(0)
)
bio = bio.drop(columns=["bio_age_5_17", "bio_age_17_"])

demo["total_demo_updates"] = (
    demo["demo_age_5_17"].fillna(0)
    + demo["demo_age_17_"].fillna(0)
)
demo = demo.drop(columns=["demo_age_5_17", "demo_age_17_"])

# -------------------------------------------------------------------
# Monthly district aggregation
# -------------------------------------------------------------------

enr_m = enr.groupby(
    ["state", "district", "year_month"],
    as_index=False
).agg(total_enrolments=("total_enrolments", "sum"))

bio_m = bio.groupby(
    ["state", "district", "year_month"],
    as_index=False
).agg(total_bio_updates=("total_bio_updates", "sum"))

demo_m = demo.groupby(
    ["state", "district", "year_month"],
    as_index=False
).agg(total_demo_updates=("total_demo_updates", "sum"))

# Merge all streams
df = (
    enr_m
    .merge(demo_m, on=["state", "district", "year_month"], how="left")
    .merge(bio_m, on=["state", "district", "year_month"], how="left")
)

df.fillna(0, inplace=True)

# -------------------------------------------------------------------
# Core operational quantities
# -------------------------------------------------------------------

df["total_updates"] = df["total_bio_updates"] + df["total_demo_updates"]
df["total_activity"] = df["total_enrolments"] + df["total_updates"]

# IMPORTANT:
# Months with extremely low activity are not informative
# and only add noise to ratios and rolling statistics.
df = df[df["total_activity"] >= 50]

# -------------------------------------------------------------------
# Pressure and composition metrics
# -------------------------------------------------------------------
# Ratios are computed only when the denominator is meaningful.

df["update_pressure_ratio"] = np.where(
    df["total_enrolments"] >= 20,
    df["total_updates"] / df["total_enrolments"],
    np.nan
)

df["maintenance_share"] = np.where(
    df["total_activity"] > 0,
    df["total_updates"] / df["total_activity"],
    np.nan
)

df = df.dropna(subset=["update_pressure_ratio", "maintenance_share"])

# Log scaling stabilizes volume comparisons across districts
df["log_activity"] = np.log1p(df["total_activity"])

# -------------------------------------------------------------------
# Regime classification (state-relative)
# -------------------------------------------------------------------
# Operational stress is meaningful only relative to a state's baseline.

df["activity_median_state"] = (
    df.groupby("state")["log_activity"].transform("median")
)

df["upr_median_state"] = (
    df.groupby("state")["update_pressure_ratio"].transform("median")
)

def classify_regime(row):
    if (
        row["log_activity"] >= row["activity_median_state"]
        and row["update_pressure_ratio"] >= row["upr_median_state"]
    ):
        return "Maintenance Overload"
    elif row["log_activity"] >= row["activity_median_state"]:
        return "Expansion"
    elif row["update_pressure_ratio"] >= row["upr_median_state"]:
        return "Maintenance-Dominant (Low Volume)"
    else:
        return "Access Deficit"

df["operational_regime"] = df.apply(classify_regime, axis=1)

# -------------------------------------------------------------------
# Time-aware signals
# -------------------------------------------------------------------

df = df.sort_values(["state", "district", "year_month"])

# Month-on-month dynamics
df["upr_change_1m"] = (
    df.groupby(["state", "district"])["update_pressure_ratio"].diff()
)

df["enrolment_growth_1m"] = (
    df.groupby(["state", "district"])["total_enrolments"].pct_change()
)

# -------------------------------------------------------------------
# Stress persistence
# -------------------------------------------------------------------

df["overload_flag"] = (df["operational_regime"] == "Maintenance Overload").astype(int)

df["overload_persistence_3m"] = (
    df.groupby(["state", "district"])["overload_flag"]
      .transform(lambda x: x.rolling(3, min_periods=1).mean())
)

df["overload_persistence_6m"] = (
    df.groupby(["state", "district"])["overload_flag"]
      .transform(lambda x: x.rolling(6, min_periods=1).mean())
)

# ---------------------------------------------------
# Stress intensity (soft measure)
# ---------------------------------------------------
# Combines how persistent overload is with how dominant
# maintenance activity has become.

df["stress_intensity"] = (
    df["maintenance_share"] * df["overload_persistence_6m"]
)


# Regime transitions
df["prev_regime"] = (
    df.groupby(["state", "district"])["operational_regime"].shift(1)
)

df["regime_changed"] = (df["operational_regime"] != df["prev_regime"]).astype(int)

df["months_in_current_regime"] = (
    df.groupby(["state", "district"])["regime_changed"].cumsum()
)

# -------------------------------------------------------------------
# Early warning logic
# -------------------------------------------------------------------
# Warning signals are intentionally simple and interpretable.

upr_spike_cutoff = df["upr_change_1m"].quantile(0.75)

df["upr_spike_flag"] = df["upr_change_1m"] > upr_spike_cutoff
df["enrolment_drop_flag"] = df["enrolment_growth_1m"] < 0

df["early_warning_flag"] = (
    df["upr_spike_flag"] & df["enrolment_drop_flag"]
)

# -------------------------------------------------------------------
# Save district-month signals (dashboard backbone)
# -------------------------------------------------------------------

district_monthly_signals = df[
    [
        "state",
        "district",
        "year_month",
        "total_enrolments",
        "total_updates",
        "update_pressure_ratio",
        "maintenance_share",
        "log_activity",
        "operational_regime",
        "prev_regime",
        "regime_changed",
        "months_in_current_regime",
        "upr_change_1m",
        "enrolment_growth_1m",
        "overload_persistence_3m",
        "overload_persistence_6m",
        "early_warning_flag",
        "stress_intensity"
    ]
]

district_monthly_signals.to_csv(
    OUTPUT_DIR / "district_monthly_signals.csv",
    index=False
)

# -------------------------------------------------------------------
# District summary (for decision cards)
# -------------------------------------------------------------------

district_summary = (
    district_monthly_signals
    .groupby(["state", "district"], as_index=False)
    .agg(
        avg_stress_intensity=("stress_intensity", "mean"),
        dominant_regime=("operational_regime", lambda x: x.iloc[-1]),
        avg_maintenance_share=("maintenance_share", "mean"),
        max_overload_persistence=("overload_persistence_6m", "max"),
        total_warning_months=("early_warning_flag", "sum"),
        observed_months=("year_month", "nunique")
    )
)

def policy_bucket(row):
    if row["observed_months"] < 3:
        return "Insufficient Signal"
    if row["max_overload_persistence"] >= 0.8 and row["avg_maintenance_share"] >= 0.7:
        return "Immediate Capacity Augmentation"
    if row["max_overload_persistence"] >= 0.5:
        return "Preventive Resource Allocation"
    if row["avg_maintenance_share"] >= 0.6:
        return "Lifecycle Transition Monitoring"
    return "Expansion / Outreach Focus"

district_summary["policy_action"] = district_summary.apply(policy_bucket, axis=1)

district_summary.to_csv(
    OUTPUT_DIR / "district_summary.csv",
    index=False
)

# -------------------------------------------------------------------
# Priority districts (national view)
# -------------------------------------------------------------------

priority_districts = district_summary[
    district_summary["policy_action"] == "Immediate Capacity Augmentation"
].sort_values(
    ["max_overload_persistence", "avg_maintenance_share"],
    ascending=False
)

priority_districts.to_csv(
    OUTPUT_DIR / "priority_districts_uidai.csv",
    index=False
)

print("✔ Operational signals generated successfully (dashboard-ready).")
