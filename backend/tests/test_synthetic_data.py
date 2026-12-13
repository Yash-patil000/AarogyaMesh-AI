"""Automated tests for Step 2 synthetic dataset generation and validation."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pandas as pd
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scripts.generate_synthetic_data import (  # noqa: E402
    DEFAULT_SEED,
    generate_synthetic_dataframes,
    validate_synthetic_datasets,
    write_synthetic_outputs,
)


def test_reproducible_generation_with_fixed_seed() -> None:
    fixed_ts = "2026-12-13T12:00:00+00:00"
    fac_a, res_a = generate_synthetic_dataframes(seed=DEFAULT_SEED, generated_at=fixed_ts)
    fac_b, res_b = generate_synthetic_dataframes(seed=DEFAULT_SEED, generated_at=fixed_ts)

    pd.testing.assert_frame_equal(fac_a, fac_b)
    pd.testing.assert_frame_equal(res_a, res_b)


def test_validation_passes_on_generated_data() -> None:
    fac_df, res_df = generate_synthetic_dataframes(seed=DEFAULT_SEED)
    report = validate_synthetic_datasets(fac_df, res_df)

    assert report["validation_passed"] is True
    assert 12 <= report["facility_count"] <= 15
    assert report["distinct_localities"] == report["facility_count"]
    assert report["duplicate_facility_codes"] == 0
    assert report["duplicate_coordinates"] == 0
    assert report["operational_status_breakdown"]["depleted"] == 1
    assert report["operational_status_breakdown"]["strained"] == 2
    assert report["operational_status_breakdown"]["operational"] >= 9


def test_rejects_out_of_bounds_coordinates() -> None:
    fac_df, res_df = generate_synthetic_dataframes(seed=DEFAULT_SEED)
    fac_df.loc[0, "latitude"] = 18.5204  # Pune latitude, outside district box
    with pytest.raises(ValueError, match="outside Chhatrapati Sambhajinagar bounds"):
        validate_synthetic_datasets(fac_df, res_df)


def test_rejects_available_exceeding_total() -> None:
    fac_df, res_df = generate_synthetic_dataframes(seed=DEFAULT_SEED)
    res_df.loc[0, "icu_beds_available"] = int(res_df.loc[0, "icu_beds_total"]) + 1
    res_df.loc[0, "baseline_icu_available"] = res_df.loc[0, "icu_beds_available"]
    with pytest.raises(ValueError, match="Capacity bounds violated"):
        validate_synthetic_datasets(fac_df, res_df)


def test_rejects_duplicate_facility_code() -> None:
    fac_df, res_df = generate_synthetic_dataframes(seed=DEFAULT_SEED)
    fac_df.loc[1, "facility_code"] = fac_df.loc[0, "facility_code"]
    with pytest.raises(ValueError, match="Duplicate facility_code"):
        validate_synthetic_datasets(fac_df, res_df)


def test_rejects_non_fictional_or_non_synthetic_records() -> None:
    fac_df, res_df = generate_synthetic_dataframes(seed=DEFAULT_SEED)
    fac_df.loc[0, "is_fictional"] = False
    with pytest.raises(ValueError, match="is_fictional=True"):
        validate_synthetic_datasets(fac_df, res_df)

    fac_df, res_df = generate_synthetic_dataframes(seed=DEFAULT_SEED)
    res_df.loc[0, "is_synthetic"] = False
    with pytest.raises(ValueError, match="is_synthetic=True"):
        validate_synthetic_datasets(fac_df, res_df)


def test_write_synthetic_outputs_creates_valid_json(tmp_path: Path) -> None:
    report = write_synthetic_outputs(
        output_dir=tmp_path,
        seed=DEFAULT_SEED,
        generated_at="2026-12-13T12:00:00+00:00",
    )
    assert report["validation_passed"] is True

    fac_json = json.loads((tmp_path / "fictional_facilities.json").read_text(encoding="utf-8"))
    res_json = json.loads((tmp_path / "synthetic_resources.json").read_text(encoding="utf-8"))
    rep_json = json.loads((tmp_path / "synthetic_validation_report.json").read_text(encoding="utf-8"))

    assert len(fac_json["records"]) == 14
    assert len(res_json["records"]) == 14
    assert res_json["is_synthetic"] is True
    assert rep_json["facility_count"] == 14
