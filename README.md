# UIDAI Operational Decision Dashboard

This project presents a district-level operational monitoring and decision-support framework for Aadhaar enrolment and update services. It is designed to help administrators identify sustained operational stress, distinguish temporary pressure from structural overload, and support evidence-based capacity planning.

The system integrates structured data cleaning, interpretable stress modelling, and an interactive dashboard to translate operational data into clear administrative signals.

## What the Project Delivers

- LGD-aligned data standardisation  
  District and state names are cleaned and aligned to official LGD reference data to ensure administrative correctness and consistency across datasets.

- Operational stress modelling  
  Districts are evaluated using maintenance dominance, persistence of overload, and stress intensity, enabling separation of transient fluctuations from chronic operational stress.

- Decision-oriented dashboard  
  A Streamlit-based dashboard presents final operational signals only, including operational regime classification, stress persistence and severity, early warning indicators, and recommended administrative actions.

- Policy-focused visualisations  
  A small set of static, report-ready figures highlights priority districts requiring immediate intervention, state-wise concentration of operational stress, and structural differences between stressed and non-stressed districts.

## Repository Structure

```
UIDAI_OPERATIONAL_DASHBOARD/
│
├── analysis/
│ ├── datacleaning.py
│ ├── model.py
│ └── datavisualization.py
│
├── dashboard/
│ └── app.py
│
├── data/
│ ├── cleaned/ # Excluded from repository (large generated files)
│ └── raw/ # Excluded from repository (sensitive input data)
│
├── outputs/
│ ├── figures/
│ ├── district_cleaning_audit.csv
│ ├── district_monthly_signals.csv
│ ├── district_summary.csv
│ └── priority_districts_uidai.csv
│
├── reference/
│ └── lgd_district_master.xlsx
│
├── .gitignore
├── README.md
└── requirements.txt
```

## Data Availability and Sensitivity

Raw input datasets and large cleaned datasets are excluded from this repository due to size and sensitivity considerations. The complete data cleaning and modelling pipeline is fully documented, and all final analytical outputs are generated from these processed datasets.

## Running the Dashboard Locally

1. Create and activate a Python virtual environment  
2. Install required dependencies:
```
pip install -r requirements.txt
```
3. Run the Streamlit application:
```
streamlit run dashboard/app.py
```

## Outputs and Interpretation

- `district_monthly_signals.csv` contains month-level operational indicators for each district.  
- `district_summary.csv` aggregates stress persistence, intensity, and regime classification.  
- `priority_districts_uidai.csv` lists districts identified for immediate administrative attention.  
- Figures generated under `outputs/figures/` are designed for direct inclusion in reports and presentations.

## Project Context

This project was developed as a data analytics and decision-support exercise focused on improving the understanding of Aadhaar operational dynamics at the district level. The emphasis is on interpretability, administrative relevance, and responsible data use, rather than predictive complexity.

## Key Design Principle

> The objective is not to report activity volumes, but to model how district operations evolve over time and identify when sustained stress requires administrative intervention.
