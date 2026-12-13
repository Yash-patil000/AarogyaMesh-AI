# Synthetic Data & Validation Interview Questions

## 1. Why did you use `numpy.random.default_rng(seed)` instead of Python's global `random.seed()`?
`default_rng(seed)` creates an isolated PCG64 generator instance that does not mutate global PRNG state, making unit tests and data pipelines deterministic even when other libraries use random numbers.

## 2. Why are `fictional_facilities.json` and `synthetic_resources.json` generated as two separate files?
It mirrors our PostgreSQL schema (`fictional_facilities` vs. `synthetic_resources`) and enforces the data-governance rule that static directory attributes and volatile synthetic capacities must remain logically separated.

## 3. Why include `baseline_*_available` fields during synthetic generation?
During live demonstrations, users mutate ICU beds, general beds, and oxygen counts to test autonomous reassessment. Storing the baseline values alongside current counts enables an atomic, deterministic simulation reset back to the seeded state.

## 4. What happens if a facility's coordinates are numerically valid WGS84 values (e.g., Pune or Mumbai) but outside Chhatrapati Sambhajinagar?
Our validator enforces a district-specific bounding box (`19.75..19.98` lat, `75.15..75.48` lng) in addition to general range checks, catching mislocated records fail-fast before database ingestion.

## 5. Why test negative validation cases (bad coordinates, duplicate IDs, capacity overflow) in `pytest`?
Testing only the happy path proves the generator works once; negative unit tests prove the validation layer actually blocks corrupted or unsafe records from entering the database.
