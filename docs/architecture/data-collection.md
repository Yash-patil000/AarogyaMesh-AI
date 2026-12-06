# Data Collection Architecture

```mermaid
flowchart TD
    A[Public Hospital Dataset] --> B[curl Download]
    B --> C[Raw CSV Storage]
    C --> D[File Inspection]
    D --> E[Dataset Validation]
    E --> F[ETL Pipeline]
    F --> G[(PostgreSQL)]
```

## Architecture Decision

Original datasets are preserved in raw storage.
Data cleaning will operate on separate copies.

Dataset redistribution requires licence verification.

Published hospital information and simulated
resource availability must remain separate.

## Implementation Status

Data collection and initial inspection are in progress.
ETL and PostgreSQL integration are planned.
