# Data Layer Redesign: Analysis & Consolidation Plan

## Objective
To analyze two raw datasets (`roles_with_descriptions.csv` and `roles_with_skills.csv`), consolidate them into a clean, production-ready master dataset (`roles_master.csv`), and generate a comprehensive data quality report without touching the application layer (FastAPI/Streamlit/RAG/etc.).

## Proposed Changes

### 1. Data Processing Script (`data_consolidation.py`)
I will create a standalone Python script `scripts/data_consolidation.py` (or similar) that performs the following steps:
- **Load Datasets:** Load `dataset1` (`roles_with_descriptions.csv`) and `dataset2` (`roles_with_skills.csv`) via Pandas.
- **Normalize Role Names:** Convert `role_name` to a standardized format (lowercase, stripped of extra spaces) to accurately identify overlaps.
- **Calculate Initial Metrics:** Compute total rows, unique roles, duplicates, and missing values per dataset, and find common roles between them.
- **Consolidate Data:** 
  - Perform an outer join/concatenation to keep ALL roles.
  - Merge overlapping fields (e.g., combining skills if a role exists in both, preserving descriptions and certifications from `dataset1`).
  - Add the `source` column (`dataset1`, `dataset2`, or `both`).
  - Remove any absolute exact row duplicates.
- **Export Data:** Save the final dataset to `data/processed/roles_master.csv`.
- **Generate Analysis Data:** Compute top skills, identify missing modern AI/ML roles (e.g., Prompt Engineer, LLM Ops), and flag data quality issues (e.g., missing descriptions).

### 2. Validation Report Artifact
Once the script runs, I will generate a comprehensive artifact (`analysis_report.md`) detailing:
- The statistical breakdown of the raw data.
- The final master dataset metrics (Unique role count, Top Skills).
- Specific data quality issues discovered.
- Strategic recommendations for data enrichment before moving to the RAG layer.

## Open Questions / User Review Required

> [!IMPORTANT]
> **Data Merging Strategy for Overlapping Roles**
> If a role (e.g., "Data Scientist") exists in *both* datasets, it will have `skills` listed in `dataset1` and `skills` listed in `dataset2`. 
> **My Proposal:** I will merge the `skills` column from both datasets into a single, deduplicated string of skills for that role. Is this the preferred approach for handling overlaps?

## Verification Plan
1. The script will be executed locally.
2. I will verify that `data/processed/roles_master.csv` exists and matches the required schema (`role_name`, `job_description`, `skills`, `certifications`, `source`).
3. The generated `analysis_report.md` will be reviewed to ensure all requested metrics are present.
