import pandas as pd
import numpy as np
import re
from pathlib import Path
from rapidfuzz import process, fuzz

# ---------------------------------------------------
# Paths
# ---------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
REF_DIR = BASE_DIR / "reference"
CLEANED_DIR = BASE_DIR / "data" / "cleaned"
AUDIT_DIR = BASE_DIR / "outputs"

CLEANED_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------
# Text normalization
# ---------------------------------------------------

def normalize_text(x):
    if pd.isna(x):
        return np.nan
    x = str(x).lower()
    x = re.sub(r"\(state\)", "", x)
    x = re.sub(r"[^\w\s]", " ", x)
    x = re.sub(r"\s+", " ", x).strip()
    return x

# ---------------------------------------------------
# LOAD LGD DISTRICT MASTER (XLSX)
# ---------------------------------------------------

lgd = pd.read_excel(REF_DIR / "lgd_district_master.xlsx")

lgd["state"] = lgd["State Name"].apply(normalize_text)
lgd["district"] = lgd["District Name (In English)"].apply(normalize_text)

lgd = lgd[["state", "district", "District LGD Code"]].drop_duplicates()

DISTRICTS_BY_STATE = (
    lgd.groupby("state")["district"]
    .apply(list)
    .to_dict()
)

# ---------------------------------------------------
# STATE CLEANING
# ---------------------------------------------------

VALID_STATES = set(DISTRICTS_BY_STATE.keys())

def clean_states(df):
    df = df.copy()
    df["state_raw"] = df["state"]
    df["state"] = df["state"].apply(normalize_text)
    df = df[df["state"].isin(VALID_STATES)]
    return df

# ---------------------------------------------------
# DISTRICT CLEANING
# ---------------------------------------------------

DISTRICT_ALIASES = {
    "ahmadabad": "ahmedabad",
    "mysore": "mysuru",
    "gulbarga": "kalaburagi",
    "shimoga": "shivamogga",
    "tumkur": "tumakuru",
    "belgaum": "belagavi",
    "bellary": "ballari",
    "bijapur": "vijayapura",
    "dohad": "dahod",
    "hazaribag": "hazaribagh",
    "purnea": "purnia",
    "dhaulpur": "dholpur",
    "jhunjhunun": "jhunjhunu",
    "kasargod": "kasaragod",
    "buldana": "buldhana",
    "sheikpura": "sheikhpura",
}

DIRECTION_GARBAGE = {
    "east", "west", "north", "south",
    "north east", "north west",
    "south east", "south west"
}

FUZZY_THRESHOLD = 92

def clean_districts(df):
    df = df.copy()
    df["district_raw"] = df["district"]
    df["district"] = df["district"].apply(normalize_text)

    df = df[df["district"].notna()]
    df = df[df["district"] != ""]
    df = df[~df["district"].isin(DIRECTION_GARBAGE)]

    df["district"] = df["district"].replace(DISTRICT_ALIASES)

    # ---- KEY OPTIMIZATION ----
    unique_pairs = df[["state", "district"]].drop_duplicates()

    mapping = {}

    for _, row in unique_pairs.iterrows():
        state = row["state"]
        district = row["district"]

        if state not in DISTRICTS_BY_STATE:
            continue

        valid = DISTRICTS_BY_STATE[state]

        if district in valid:
            mapping[(state, district)] = (district, 100)
            continue

        match, score, _ = process.extractOne(
            district, valid, scorer=fuzz.token_sort_ratio
        )

        if score >= FUZZY_THRESHOLD:
            mapping[(state, district)] = (match, score)

    # Apply mapping
    df["district_match"] = df.apply(
        lambda r: mapping.get((r["state"], r["district"]), (np.nan, np.nan))[0],
        axis=1
    )

    df["district_match_score"] = df.apply(
        lambda r: mapping.get((r["state"], r["district"]), (np.nan, np.nan))[1],
        axis=1
    )

    df = df.dropna(subset=["district_match"])
    df["district"] = df["district_match"]

    return df


# ---------------------------------------------------
# PIPELINE
# ---------------------------------------------------

def process_dataset(df, name):
    print(f"Processing {name}...")

    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce", dayfirst=True)
    df = df.dropna(subset=["date"])
    df["year_month"] = df["date"].dt.to_period("M")

    df = clean_states(df)
    df = clean_districts(df)

    return df

# ---------------------------------------------------
# LOAD + RUN
# ---------------------------------------------------

enr = pd.concat([pd.read_csv(f) for f in (RAW_DIR / "enrolment").glob("*.csv")])
bio = pd.concat([pd.read_csv(f) for f in (RAW_DIR / "biometric").glob("*.csv")])
demo = pd.concat([pd.read_csv(f) for f in (RAW_DIR / "demographic").glob("*.csv")])

enr_c = process_dataset(enr, "Enrolment")
bio_c = process_dataset(bio, "Biometric")
demo_c = process_dataset(demo, "Demographic")

# ---------------------------------------------------
# AUDIT
# ---------------------------------------------------

audit = pd.concat([
    enr_c[["state_raw", "district_raw", "state", "district", "district_match_score"]],
    bio_c[["state_raw", "district_raw", "state", "district", "district_match_score"]],
    demo_c[["state_raw", "district_raw", "state", "district", "district_match_score"]],
]).drop_duplicates()

audit.to_csv(AUDIT_DIR / "district_cleaning_audit.csv", index=False)

# ---------------------------------------------------
# EXPORT
# ---------------------------------------------------

enr_c.to_csv(CLEANED_DIR / "aadhaar_enrolment_cleaned.csv", index=False)
bio_c.to_csv(CLEANED_DIR / "aadhaar_biometric_updates_cleaned.csv", index=False)
demo_c.to_csv(CLEANED_DIR / "aadhaar_demographic_updates_cleaned.csv", index=False)

print("✔ LGD-backed, dashboard-safe data generated.")
