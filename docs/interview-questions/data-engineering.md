# Data Engineering and Automation Interview Questions

## 1. Why did you use a Python virtual environment?

To isolate project dependencies and avoid conflicts
with system-level Python packages.

## 2. What is the difference between a Series and DataFrame?

A Series is one-dimensional, whereas a DataFrame
is a two-dimensional labeled tabular structure.

## 3. Why did you perform EDA?

To understand the dataset and identify missing,
inconsistent and unreliable information before
application development.

## 4. What is ETL?

Extract, Transform and Load is a process for preparing
source information and loading it into a destination.

## 5. How did you validate dataset integrity?

By calculating a SHA256 checksum and comparing it
with the previously recorded checksum.

## 6. How did you handle missing hospital resources?

Unverified attributes were treated as unknown.
Resource availability will be simulated separately.

## 7. Why did you generate a JSON report?

JSON provides structured, machine-readable output
that can be consumed by automation pipelines.

## 8. How did you make the analysis reproducible?

Using Git, Python dependency files, dataset checksums
and reusable Python scripts.

## 9. How will you integrate the script with Jenkins?

Jenkins will install dependencies, execute the script,
validate results and archive the generated report.

This integration is currently planned.

## 10. Does coordinate range validation prove accuracy?

No. Coordinates can satisfy numerical boundaries
while representing an incorrect geographical location.

## 11. What is the difference between data validation
and data verification?

Validation checks predefined rules.

Verification checks information against authoritative
evidence or trusted sources.

## 12. What challenges did you face?

- Killercoda environment expiration.
- Missing geographical information.
- Zero placeholder values.
- Unreliable bed capacity attributes.
- Historical district naming.
- Unverified dataset licensing.

## 13. Why did you automate the analysis?

To eliminate repetitive commands, improve consistency
and prepare the workflow for CI/CD integration.

## 14. What is a fail-fast mechanism?

Stopping execution immediately when a critical
requirement is not satisfied.

## 15. Why are synthetic resources necessary?

The source does not provide verified live resource
availability. Synthetic data enables a controlled,
clearly labeled demonstration without making
unsupported claims about actual hospitals.

