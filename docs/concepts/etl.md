# Extract, Transform and Load

## Definition

ETL is a data engineering process that extracts
information from a source, transforms it into a
required format and loads it into a destination.

## Extract

Read the source hospital CSV using Pandas.

Preserve the original dataset and its checksum.

## Transform

- Normalize state labels.
- Normalize historical district names.
- Identify missing information.
- Detect zero placeholder candidates.
- Identify potential duplicate records.
- Extract latitude and longitude.
- Validate coordinate ranges.
- Select prototype candidates.

## Load

The planned destination is PostgreSQL.

The hospital directory and synthetic resource data
will be stored in separate database structures.

## Proposed Architecture

```mermaid
flowchart LR
    A[Raw CSV] --> B[Python Extract]
    B --> C[Validation and Transformation]
    C --> D[Candidate Records]
    D --> E[(PostgreSQL)]
```

## ETL vs ELT

| ETL | ELT |
|---|---|
| Transform before loading | Load before transformation |
| External processing | Destination-side processing |
| Suitable for controlled ingestion | Suitable for supported analytical platforms |

## Project Status

Extraction: Implemented.

Initial transformation: Implemented.

Database loading: Planned for Day 2.

Dataset licensing and verification remain unresolved.

