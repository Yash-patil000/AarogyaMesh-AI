# Exploratory Data Analysis

## Definition

Exploratory Data Analysis (EDA) is the process of
examining data to understand its structure, distribution,
relationships and potential quality issues.

## EDA Workflow

1. Load the dataset.
2. Inspect rows and columns.
3. Examine data types.
4. Identify missing information.
5. Identify placeholder values.
6. Detect duplicate records.
7. Analyze numerical distributions.
8. Analyze geographical attributes.
9. Document findings.

## Python Operations

    df.head()
    df.tail()
    df.shape
    df.info()
    df.describe()
    df.isna().sum()
    df.duplicated().sum()

Calculate missing value percentages:

    missing_percentage = df.isna().mean() * 100

Calculate deep memory usage:

    df.memory_usage(deep=True).sum()

## Findings in AarogyaMesh AI

- Total records: 30,273
- Total attributes: 48
- Null cells: 34,563
- Zero placeholder candidates: 1,121,188
- Potential duplicate records: 571
- Missing or invalid coordinates: 19,430

## Engineering Decisions

- Preserve the original dataset.
- Treat unverified resource attributes as unknown.
- Perform geographical validation.
- Separate directory data from simulated resources.
- Generate aggregate quality reports.

## Importance

EDA reduces the risk of developing applications using
incorrect assumptions about source information.

It supports data-driven engineering decisions.

