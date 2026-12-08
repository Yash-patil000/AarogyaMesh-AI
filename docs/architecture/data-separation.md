# Directory and Synthetic Resource Architecture

## Objective

Maintain a clear separation between hospital directory
information and simulated resource availability.

## Architecture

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

## Directory Data

Proposed attributes:

- Hospital ID
- Hospital name
- Original district name
- Normalized district name
- Latitude
- Longitude
- Source information
- Verification status

## Synthetic Resource Data

Proposed attributes:

- Simulation record ID
- Facility ID
- Simulated available beds
- Simulated ICU availability
- Simulated ventilator availability
- Simulated oxygen availability
- Simulation timestamp
- Synthetic data indicator

## Separation Principles

- Directory attributes remain distinguishable from
  simulated resource information.
- Unknown attributes must not be presented as verified.
- Synthetic resources must be clearly labeled.
- Public demonstrations should use fictional facilities
  unless directory usage rights have been established.
- Patient information must not be collected.
- The prototype must not support actual emergency
  dispatch or hospital admission decisions.

## Agentic AI Responsibilities

The planned AI agent will:

1. Receive a simulated resource request.
2. Query simulated resource availability.
3. Evaluate demonstration constraints.
4. Identify matching fictional scenarios.
5. Explain the simulated result.

The agent will not provide clinical recommendations.

## Implementation Status

The architecture is proposed.

Database, simulator, API and AI components will be
implemented during subsequent development phases.

