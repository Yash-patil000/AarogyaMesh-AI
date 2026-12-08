# Data Governance and Reproducibility

## Data Governance

Data governance defines rules and responsibilities
for managing information securely and responsibly.

## Data Provenance

The origin and history of source information.

## Data Lineage

The movement and transformation of information
from its source to its destination.

## Data Integrity

Protection against unintended data modification.

The project uses SHA256 checksums:

    sha256sum data/raw/hospital_directory.csv

A checksum confirms file integrity relative to a
known checksum, not factual accuracy or authenticity.

## Reproducibility

The ability to repeat technical operations and
obtain consistent results.

Project mechanisms include:

- Git version control.
- Python dependency files.
- Automated analysis scripts.
- Dataset checksum verification.
- Killercoda environment recovery.
- Technical documentation.

## Project Governance Rules

- Preserve original source information.
- Exclude unnecessary personal information.
- Restrict raw dataset redistribution.
- Track dataset licensing status.
- Track hospital verification status.
- Clearly label synthetic resource availability.
- Do not collect patient information.
- Do not use the prototype for actual emergency decisions.

