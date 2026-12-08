# Hospital Dataset Analysis and Data Quality Report

## 1. Project Information

- Project: AarogyaMesh AI
- Target Region: Chhatrapati Sambhajinagar, Maharashtra
- Analysis Date: 07 December 2026
- Documentation Date: 08 December 2026
- Environment: Killercoda Linux
- Analysis Tools: Python and Pandas
- Report Version: 1.0
- Project Status: Prototype Development

## 2. Executive Summary

AarogyaMesh AI is a proposed cloud-native and agentic AI
platform for demonstrating hospital resource discovery
and simulated resource matching.

The hospital directory dataset was analyzed at national,
state and district levels to determine its suitability
for the proposed application.

The analysis identified missing geographical information,
unreliable resource attributes, zero placeholder values
and geographical inconsistencies.

The directory dataset will be treated as unverified.
Resource availability will be generated separately
using a clearly labeled synthetic simulator.

## 3. Dataset Source

- Dataset: Indian Hospital Directory
- Format: CSV
- Local Path: data/raw/hospital_directory.csv
- Collection Method: curl HTTP download
- Source: Third-party GitHub repository
- Original Provenance: Unverified
- Redistribution License: Unverified
- Data Freshness: Unverified

The source URL and SHA256 checksum are maintained in:

    docs/data-sources/dataset-register.md

## 4. Analysis Methodology

1. Dataset collection and integrity verification.
2. Dataset schema inspection.
3. Exploratory data analysis.
4. Missing value identification.
5. Zero placeholder detection.
6. Duplicate record analysis.
7. Numeric bed capacity validation.
8. Geographical coordinate validation.
9. Maharashtra state filtering.
10. District alias normalization.
11. Prototype candidate selection.
12. Automated JSON report generation.

## 5. National Dataset Analysis

| Parameter | Result |
|---|---:|
| Total records | 30,273 |
| Total columns | 48 |
| Deep memory usage | 53.62 MiB |
| Total null cells | 34,563 |
| Zero placeholder candidates | 1,121,188 |
| Exact duplicate rows | 0 |
| Duplicate serial numbers | 0 |
| Potential duplicate hospitals | 571 |
| Range-valid coordinate pairs | 10,843 |
| Missing or invalid coordinates | 19,430 |
| Positive numeric bed values | 55 |
| Zero bed values | 30,209 |
| Missing or non-numeric bed values | 9 |

The maximum reported bed capacity is approximately
9.69 billion, which is implausible.

Numeric validity does not establish factual accuracy.

## 6. Maharashtra Dataset Analysis

| Parameter | Result |
|---|---:|
| Total records | 4,807 |
| National dataset share | 15.88% |
| Distinct district labels | 35 |
| Range-valid coordinate pairs | 2,990 |
| Missing or invalid coordinates | 1,817 |
| Potential duplicate records | 79 |
| Positive numeric bed values | 32 |
| Zero bed values | 4,775 |

### Hospital Category Distribution

| Category | Records |
|---|---:|
| Zero / potentially unknown | 4,630 |
| Private | 121 |
| Public / Government | 56 |

## 7. Chhatrapati Sambhajinagar Analysis

The dataset uses the historical district name Aurangabad.

The original district label will be preserved while
Chhatrapati Sambhajinagar will be used as the normalized
district name.

| Parameter | Result |
|---|---:|
| District source records | 118 |
| Range-valid coordinate pairs | 81 |
| Missing coordinates | 37 |
| Coordinate coverage | 68.64% |
| Potential name-based duplicates | 0 |
| Duplicate serial numbers | 0 |
| Positive numeric bed values | 0 |
| Zero bed values | 118 |
| Prototype candidate records | 81 |

The geographical scope is the district, not exclusively
the municipal city area.

## 8. Local Resource Attribute Analysis

| Attribute | Zero values | Percentage |
|---|---:|---:|
| Hospital Category | 118 | 100% |
| Hospital Care Type | 118 | 100% |
| Specialties | 118 | 100% |
| Facilities | 118 | 100% |
| Emergency Services | 118 | 100% |
| Total Beds | 118 | 100% |

Zero values must not be interpreted as confirmed
absence of medical services or resources.

## 9. Critical Findings

### Missing Information

A substantial portion of the national dataset lacks
usable geographical coordinates.

### Placeholder Values

Approximately 77.16% of national dataset cells contain
zero placeholder candidates.

These values require field-specific interpretation.

### Geographical Inconsistency

Some records contain addresses suggesting locations
outside the target district.

Multiple facilities share identical coordinates.

### Facility Classification

Some records may represent medical stores rather
than operational hospitals.

### Resource Reliability

The dataset does not contain verified real-time
hospital resource availability.

### Duplicate Detection

Name-based duplicate detection identifies potential
duplicates only. Zero detected duplicates does not
prove that all facilities are unique.

## 10. Data Quality Risk Assessment

| Risk | Severity | Mitigation |
|---|---|---|
| Missing coordinates | High | Directory-only records |
| Incorrect coordinates | High | Geographical verification |
| Unreliable bed capacity | Critical | Exclude from resource decisions |
| Unknown categories | High | Preserve unknown status |
| Duplicate facilities | Medium | Identity verification |
| Incorrect facility types | High | Facility verification |
| Unverified licensing | High | Restrict redistribution |
| Outdated information | High | Track verification status |

## 11. Data Processing Architecture

```mermaid
flowchart TD
    A[Raw Hospital Dataset] --> B[Schema Validation]
    B --> C[National Data Analysis]
    C --> D[Maharashtra Filtering]
    D --> E[District Filtering]
    E --> F[Coordinate Validation]
    F --> G[Prototype Candidates]
    G --> H[Aggregate JSON Report]
    H --> I[Technical Documentation]
```

## 12. Proposed Application Architecture

```mermaid
flowchart TD
    A[Hospital Directory] --> B[Directory Validation]
    B --> C[(Hospital Directory Table)]
    D[Synthetic Resource Simulator] --> E[(Simulated Resource Table)]
    C --> F[FastAPI Backend]
    E --> F
    F --> G[Agentic AI Simulation]
    G --> H[React Dashboard]
    F --> H
```

Directory information and simulated resources will
remain logically separated.

## 13. Implementation Decisions

| Component | Decision |
|---|---|
| Hospital directory | Unverified source attributes |
| Hospital map | Coordinate candidates pending verification |
| Hospital classification | Unknown unless verified |
| Hospital specialties | Unknown unless verified |
| Bed availability | Synthetic simulation |
| ICU availability | Synthetic simulation |
| Ventilator availability | Synthetic simulation |
| Oxygen availability | Synthetic simulation |
| Agentic AI | Simulated resource matching |
| Database | PostgreSQL |
| Backend | FastAPI |
| Frontend | React and Leaflet |

## 14. Security and Ethical Considerations

- Do not collect patient information.
- Exclude unnecessary personal contact information.
- Preserve original source attributes.
- Do not redistribute the raw dataset until licensing
  and redistribution rights are established.
- Clearly label synthetic resource availability.
- Do not present unverified facilities as verified.
- Do not provide clinical recommendations.
- Do not use the prototype for actual emergency
  dispatch or hospital admission decisions.

## 15. Reproducibility

Python analysis script:

    scripts/analyze_hospital_dataset.py

Dependency file:

    requirements-data.txt

Execute the analysis:

    python scripts/analyze_hospital_dataset.py

Generated aggregate report:

    docs/research/dataset-analysis.json

The raw dataset remains excluded from Git.

Dataset integrity is checked using SHA256.

## 16. Future Improvements

- Verify dataset provenance and licensing.
- Validate hospital identities and facility types.
- Verify geographical coordinates.
- Implement automated data quality tests.
- Integrate data validation with Jenkins.
- Implement PostgreSQL data ingestion.
- Develop the synthetic resource simulator.
- Introduce verification status tracking.
- Implement application monitoring.

## 17. Conclusion

The analysis identified 118 district source records,
including 81 records satisfying initial hospital
name and coordinate range checks.

These records represent unverified prototype candidates,
not confirmed operational hospitals.

AarogyaMesh AI can proceed as a controlled demonstration
that separates directory information from simulated
hospital resource availability.

Production deployment requires authoritative, licensed,
accurate and regularly updated information.

