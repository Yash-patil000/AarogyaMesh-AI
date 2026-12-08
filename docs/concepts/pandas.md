# Pandas

## Definition

Pandas is an open-source Python library used for
structured data analysis and transformation.

## Core Data Structures

### Series

A one-dimensional labeled data structure.

### DataFrame

A two-dimensional labeled tabular data structure.

## Implementation in AarogyaMesh AI

Load the hospital dataset:

    import pandas as pd

    df = pd.read_csv(
        "data/raw/hospital_directory.csv",
        low_memory=False
    )

Inspect dataset dimensions:

    df.shape

Inspect column names:

    df.columns.tolist()

Inspect data types:

    df.dtypes

Identify missing values:

    df.isna().sum()

Identify exact duplicate rows:

    df.duplicated().sum()

Calculate state distribution:

    df["State"].value_counts()

Normalize state labels:

    state_normalized = (
        df["State"]
        .astype("string")
        .str.strip()
        .str.casefold()
    )

Filter Maharashtra records:

    mh_df = df[
        state_normalized.eq("maharashtra").fillna(False)
    ].copy()

Convert numeric attributes:

    beds = pd.to_numeric(
        df["Total_Num_Beds"],
        errors="coerce"
    )

## Project Results

- National records: 30,273
- Dataset columns: 48
- Maharashtra records: 4,807
- Target district records: 118
- Unverified prototype candidates: 81

## Advantages

- Efficient tabular data processing.
- Missing value detection.
- Flexible data filtering.
- Data type conversion.
- Integration with databases and Python applications.

## Official Reference

https://pandas.pydata.org/docs/

