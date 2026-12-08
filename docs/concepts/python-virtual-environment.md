# Python Virtual Environment

## Definition

A Python virtual environment provides an isolated
environment for project-specific Python dependencies.

## Why It Is Required

- Prevent dependency conflicts.
- Avoid modifying system Python packages.
- Maintain project-specific package versions.
- Improve environment reproducibility.

## Implementation in AarogyaMesh AI

Create the virtual environment:

    python3 -m venv .venv

Activate the environment:

    source .venv/bin/activate

Verify the environment:

    which python
    python --version
    echo $VIRTUAL_ENV

Install project dependencies:

    python -m pip install pandas

Record installed dependencies:

    python -m pip freeze > requirements-data.txt

Restore dependencies:

    python -m pip install -r requirements-data.txt

Validate dependencies:

    python -m pip check

Deactivate the environment:

    deactivate

## Git Integration

The .venv directory is excluded from Git because it
contains generated and platform-specific files.

The requirements-data.txt file is version-controlled.

## DevOps Integration

The dependency file can be reused during Docker image
builds, Jenkins pipeline execution and environment recovery.

A virtual environment provides Python package isolation,
whereas Docker provides broader application isolation.

## Official References

- https://docs.python.org/3/library/venv.html
- https://pip.pypa.io/en/stable/

