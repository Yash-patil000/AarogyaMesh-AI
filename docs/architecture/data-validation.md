# Data Validation Architecture

## Objective

Identify structural and record-level data quality
issues before application development.

## Validation Architecture

```mermaid
flowchart TD
    A[Raw Dataset] --> B{File and Schema Valid?}
    B -->|No| C[Stop Execution]
    B -->|Yes| D[Quality Analysis]
    D --> E[Missing Value Detection]
    D --> F[Duplicate Detection]
    D --> G[Resource Attribute Analysis]
    D --> H[Name and Coordinate Checks]
    H --> I{Candidate Criteria Met?}
    I -->|Yes| J[Unverified Candidate]
    I -->|No| K[Excluded from Candidate Set]
    E --> L[Aggregate Quality Report]
    F --> L
    G --> L
    J --> L
    K --> L
```

## Validation Rules

| Rule | Current Action |
|---|---|
| Missing dataset | Stop execution |
| Missing required columns | Stop execution |
| Empty dataset | Stop execution |
| Missing regional records | Stop execution |
| Missing hospital name | Exclude from candidate set |
| Invalid coordinate pair | Exclude from candidate set |
| Duplicate records | Report for investigation |
| Zero resource attributes | Report as placeholder candidates |
| Unreliable resource information | Exclude from real resource decisions |

## District Analysis Results

| Metric | Result |
|---|---:|
| Source records | 118 |
| Initial candidates | 81 |
| Missing coordinates | 37 |
| Positive bed capacity values | 0 |

## Fail-Fast Mechanism

Critical dataset-level errors raise Python exceptions
and prevent further processing.

## Record-Level Quality Issues

Individual quality issues are reported without
automatically deleting the original source records.

## Validation vs Verification

Validation checks predefined technical rules.

Verification establishes factual accuracy using
authoritative evidence.

Passing coordinate range validation does not establish
the actual location or operational status of a hospital.

## Future Improvements

- District boundary validation.
- Hospital identity verification.
- Facility classification verification.
- Automated unit tests.
- Data quality regression testing.

