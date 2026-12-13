# Synthetic Data Generation & Validation Concepts

## 1. Technology Introduction

AarogyaMesh AI uses **Python 3.12**, **NumPy (`default_rng`)**, and **Pandas** to synthesize and validate healthcare resource simulation datasets before seeding PostgreSQL.

## 2. Purpose and Importance

1. **Governance Compliance:** Protects against exposing unverified third-party hospital listings or presenting simulated availability as live hospital telemetry.
2. **Reproducibility:** Using a fixed random seed (`20261213`) ensures every developer and automated test suite produces identical baseline capacities and facility states.
3. **Fail-Fast Quality Gate:** Invalid coordinates, impossible capacities (`available > total`), or duplicate facility codes fail immediately during generation rather than corrupting database tables.

## 3. Working Principle

1. **Separated Schemas:** Fictional facility identities and coordinates (`FICTIONAL_FACILITY_SPECS`) are defined independently from synthetic bed/oxygen telemetry.
2. **Seeded PRNG (`np.random.default_rng`):** Generates tier-appropriate capacities (`Tertiary Hub`, `Secondary Center`, `Primary & ICU Support`, `Trauma & Support Unit`, `Community Clinic`) and deterministically designates 1 `depleted` and 2 `strained` facilities for immediate map/dashboard contrast.
3. **Haversine Spatial Check:** Computes great-circle distance between every pair of fictional facilities to ensure markers do not collide on the Leaflet map (`>= 0.25 km` apart).
4. **Baseline Snapshot Capture:** Records `baseline_*_available` alongside current `*_available` so the future simulation reset endpoint can restore exact seeded counts atomically.

## 4. Industry Use Cases

- **Digital Twin & Surge Simulators:** Emergency planners test hospital load-balancing dashboards using synthetic capacity profiles before connecting live HL7/FHIR feeds.
- **CI/CD Test Fixtures:** Deterministic JSON seeds enable repeatable integration tests without depending on mutable external datasets.
- **Privacy-Preserving Demos:** Publicly demonstrable healthcare AI prototypes avoid real patient records and unverified facility claims.

## 5. Troubleshooting

| Issue | Cause | Fix |
|---|---|---|
| `ValueError: One or more coordinates fall outside Chhatrapati Sambhajinagar bounds` | Facility latitude/longitude falls outside `[19.75..19.98, 75.15..75.48]` | Verify decimal degrees for the locality in `FICTIONAL_FACILITY_SPECS` |
| `ValueError: Capacity bounds violated` | Available count `< 0` or `> total` | Ensure mutation/generator clamps available counts to `[0, total]` |
| `pip.exe` blocked by Windows App Control | `.venv\Scripts\pip.exe` wrapper restricted | Invoke `backend\.venv\Scripts\python.exe -m pip ...` directly |
