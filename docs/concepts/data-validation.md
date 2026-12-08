# Data Validation

## Definition

Data validation checks whether information satisfies
predefined structural and business rules.

## Validation Types

| Type | Purpose |
|---|---|
| Schema validation | Check required columns |
| Type validation | Check expected data types |
| Range validation | Check numerical boundaries |
| Null validation | Identify missing information |
| Uniqueness validation | Identify duplicate values |
| Business validation | Check domain-specific rules |

## Schema Validation

    required = {"Hospital_Name", "State", "District"}

    missing = required - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

## Coordinate Validation

Latitude must be between -90 and 90.

Longitude must be between -180 and 180.

The coordinate pair (0, 0) is excluded from the
project candidate selection.

Range validity does not establish geographical accuracy.

## Bed Capacity Validation

Numeric conversion:

    beds = pd.to_numeric(
        df["Total_Num_Beds"],
        errors="coerce"
    )

Positive numeric values are not automatically reliable.

Zero values may represent unknown information.

## Project Findings

- District source records: 118
- Range-valid coordinates: 81
- Missing coordinates: 37
- Positive bed capacity values: 0

## Validation Strategy

Critical schema failures stop the analysis.

Record-level quality issues are reported and flagged.

Unverified medical resource information is excluded
from real-world resource decisions.

