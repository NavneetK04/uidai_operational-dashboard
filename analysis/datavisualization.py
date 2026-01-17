# UIDAI Operational Analytics – Static Visualizations
#
# Purpose:
# Generate clear, publication-ready figures for reporting and evaluation.

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# ---------------------------------------------------
# Global style
# ---------------------------------------------------

sns.set_theme(
    style="whitegrid",
    context="talk",
    font_scale=0.9
)

# ---------------------------------------------------
# Paths
# ---------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"
FIG_DIR = OUTPUT_DIR / "figures"

FIG_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------
# Load final model outputs
# ---------------------------------------------------

summary = pd.read_csv(OUTPUT_DIR / "district_summary.csv")

# ---------------------------------------------------
# Helper: safe save (prevents cutoff)
# ---------------------------------------------------

def save_fig(path):
    plt.tight_layout() 
    plt.savefig(path, dpi=300, bbox_inches="tight")
    plt.close()

critical = summary[
    (summary["avg_stress_intensity"] >= 0.6) &
    (summary["max_overload_persistence"] >= 0.8)
].sort_values("avg_stress_intensity", ascending=False)

plt.figure(figsize=(10, 6))

sns.barplot(
    data=critical.head(15),
    x="avg_stress_intensity",
    y="district",
    palette=["#b11226"]
)

plt.title("Districts Requiring Immediate Capacity Augmentation")
plt.xlabel("Average Stress Intensity")
plt.ylabel("District")

save_fig(FIG_DIR / "critical_districts_capacity_augmentation.png")


state_stress = (
    summary
    .groupby("state", as_index=False)
    .agg(avg_state_stress=("avg_stress_intensity", "mean"))
    .sort_values("avg_state_stress", ascending=False)
    .head(15)
)

plt.figure(figsize=(12, 8))

sns.barplot(
    data=state_stress,
    x="avg_state_stress",
    y="state",
    palette=sns.color_palette("Reds_r", n_colors=15)
)

plt.title("State-wise Concentration of Operational Stress")
plt.xlabel("Average Stress Intensity")
plt.ylabel("State")

save_fig(FIG_DIR / "state_concentration_of_stress.png")


summary["stress_group"] = summary["avg_stress_intensity"].apply(
    lambda x: "High Stress Districts" if x >= 0.6 else "Other Districts"
)

profile = summary.groupby("stress_group").agg(
    avg_maintenance_share=("avg_maintenance_share", "mean"),
    avg_persistence=("max_overload_persistence", "mean")
).reset_index()

profile_melted = profile.melt(
    id_vars="stress_group",
    value_vars=["avg_maintenance_share", "avg_persistence"],
    var_name="Metric",
    value_name="Value"
)

plt.figure(figsize=(8, 6))

sns.barplot(
    data=profile_melted,
    x="Metric",
    y="Value",
    hue="stress_group",
    palette=["#9ecae1", "#b11226"]
)

plt.title("Operational Profile: Stressed vs Other Districts")
plt.xlabel("")
plt.ylabel("Average Value")

plt.legend(
    title="District Category",
    bbox_to_anchor=(1.05, 1), 
    loc='upper left', 
    borderaxespad=0.
)

save_fig(FIG_DIR / "operational_profile_comparison.png")


print("✔ Final static visualizations generated successfully.")
