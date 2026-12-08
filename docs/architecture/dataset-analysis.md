# Dataset Processing Architecture

## Overview

The dataset processing architecture of AarogyaMesh AI
provides a repeatable workflow for analyzing hospital
directory information.

## Architecture Diagram

```mermaid
flowchart TD
    A[Third-party Hospital CSV] --> B[Raw Data Storage]
    B --> C[Python and Pandas]
    C --> D[Schema Validation]
    D --> E[National Dataset: 30273 Records]
    E --> F[Maharashtra: 4807 Records]
    F --> G[Target District: 118 Records]
    G --> H[Name and Coordinate Checks]
    H --> I[81 Unverified Candidates]
    I --> J[Aggregate JSON Report]
    J --> K[Research Documentation]
```

## Component Responsibilities

| Component | Responsibility |
|---|---|
| Raw storage | Preserve original source information |
| Python | Execute processing logic |
| Pandas | Analyze structured information |
| Schema validation | Verify required attributes |
| Regional filtering | Select geographical records |
| Candidate selection | Apply initial quality checks |
| JSON report | Store aggregate analysis results |
| Markdown | Document research findings |

## Input

    data/raw/hospital_directory.csv

## Processing Script

    scripts/analyze_hospital_dataset.py

## Output

    docs/research/dataset-analysis.json

    docs/research/hospital-dataset-analysis.md

## Design Principles

- Preserve the original source dataset.
- Separate raw data from generated reports.
- Use reusable processing functions.
- Maintain reproducible dependencies.
- Record data quality limitations.
- Restrict raw dataset redistribution.

## Implementation Status

The dataset analysis and aggregate reporting workflow
has been implemented.

Persistent database ingestion and hospital verification
remain pending.

