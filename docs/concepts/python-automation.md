# Python Automation

## Definition

Automation is the execution of repeatable operations
with minimal manual intervention.

## Implementation in AarogyaMesh AI

Script:

    scripts/analyze_hospital_dataset.py

Execute:

    python scripts/analyze_hospital_dataset.py

## Script Responsibilities

- Load the source dataset.
- Validate required columns.
- Analyze national data quality.
- Filter Maharashtra records.
- Filter target district records.
- Validate coordinate ranges.
- Select prototype candidates.
- Generate an aggregate JSON report.

## Modular Programming

The script uses separate functions:

- normalize()
- validate_coordinates()
- analyze_quality()
- main()

Modular functions improve readability, maintainability
and future automated testing.

## Fail-Fast Mechanism

The script raises exceptions when critical requirements
such as dataset availability or required columns fail.

## JSON Serialization

Python dictionaries are converted into JSON using:

    json.dumps(report, indent=4)

## Deterministic Output

Identical input data, script and dependency versions
should generate identical aggregate reports.

## DevOps Integration

```mermaid
flowchart TD
    A[GitHub Repository] --> B[Future Jenkins Pipeline]
    B --> C[Install Dependencies]
    C --> D[Execute Python Analysis]
    D --> E[Validate Results]
    E --> F[Publish Aggregate Report]
```

Jenkins integration is planned and has not yet been
implemented.

