# Synthetic Data Generation & Validation Architecture

## 1. Purpose

Day-1 analysis of the external hospital directory dataset ([hospital-dataset-analysis.md](file:///D:/Devops-Project/AarogyaMesh-AI/docs/research/hospital-dataset-analysis.md)) revealed 0 positive bed values, missing coordinates, unverified facility classifications, and unverified redistribution licensing. To prevent unverified data from being presented as confirmed hospital capacity, AarogyaMesh AI generates a **separate, reproducible synthetic dataset** of **14 fictional facilities** across Chhatrapati Sambhajinagar.

---

## 2. Pipeline Architecture

```mermaid
flowchart TD
    SEED["Fixed Random Seed (20261213)"] --> GEN["Pandas + NumPy Generator<br/>(generate_synthetic_data.py)"]
    SPEC["14 Fictional Locality Specs<br/>(Chhatrapati Sambhajinagar)"] --> GEN
    GEN --> FAC_DF["Fictional Facilities DataFrame"]
    GEN --> RES_DF["Synthetic Resources DataFrame"]
    FAC_DF --> VAL["Deterministic Validator<br/>(Schema, Bounds, Duplicates, Governance)"]
    RES_DF --> VAL
    VAL -->|Pass| OUT1["data/synthetic/fictional_facilities.json"]
    VAL -->|Pass| OUT2["data/synthetic/synthetic_resources.json"]
    VAL -->|Pass| OUT3["data/synthetic/synthetic_validation_report.json"]
    VAL -->|Fail| ERR["Fail-Fast ValueError"]
```

---

## 3. Implementation Details

- **Script:** [backend/scripts/generate_synthetic_data.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/scripts/generate_synthetic_data.py)
- **Automated Tests:** [backend/tests/test_synthetic_data.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/tests/test_synthetic_data.py)
- **Output Artifacts:**
  - `data/synthetic/fictional_facilities.json` — Static directory metadata (`facility_code`, `name`, `locality`, `district_normalized`, `latitude`, `longitude`, `facility_tier`, `verification_status="fictional_demo"`, `is_fictional=True`).
  - `data/synthetic/synthetic_resources.json` — Synthetic telemetry (`icu_beds_*`, `general_beds_*`, `oxygen_units_*`, `baseline_*`, `operational_status`, `is_synthetic=True`, `generated_at`).
  - `data/synthetic/synthetic_validation_report.json` — Aggregate verification metrics and governance summary.

### Validation Rules Enforced

| Check Category | Rule Enforced |
|---|---|
| Schema & Cardinality | Required columns present, zero nulls, `12 <= facility_count <= 15`, 1:1 facility-to-resource key match |
| Coordinates | `latitude in [19.75, 19.98]`, `longitude in [75.15, 75.48]`, pairwise Haversine distance `>= 0.25 km` |
| Capacity Constraints | `total >= 0`, `0 <= available <= total`, `baseline == available`, depleted rows must have `0` available units |
| Duplicate Detection | Unique `facility_code`, unique `(name, locality)`, unique `(latitude, longitude)` |
| Data Governance | `is_fictional == True`, `verification_status == 'fictional_demo'`, `is_synthetic == True` |
