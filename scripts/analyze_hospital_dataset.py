import json
from pathlib import Path

import pandas as pd


# Project paths
ROOT = Path(__file__).resolve().parents[1]

DATASET = ROOT / "data/raw/hospital_directory.csv"

REPORT = ROOT / "docs/research/dataset-analysis.json"


# Required dataset columns
REQUIRED_COLUMNS = {
    "Sr_No",
    "Hospital_Name",
    "Hospital_Category",
    "Hospital_Care_Type",
    "State",
    "District",
    "Location_Coordinates",
    "Total_Num_Beds",
    "Specialties",
    "Facilities",
    "Emergency_Services",
}


def normalize(series):
    return series.astype("string").str.strip().str.casefold()


def validate_coordinates(data):
    coords = (
        data["Location_Coordinates"]
        .astype("string")
        .str.split(",", n=1, expand=True)
        .reindex(columns=[0, 1])
    )

    latitude = pd.to_numeric(coords[0], errors="coerce")
    longitude = pd.to_numeric(coords[1], errors="coerce")

    valid = (
        latitude.between(-90, 90)
        & longitude.between(-180, 180)
        & ~(latitude.eq(0) & longitude.eq(0))
    ).fillna(False)

    return latitude, longitude, valid


def analyze_quality(data):
    beds = pd.to_numeric(
        data["Total_Num_Beds"],
        errors="coerce"
    )

    zeros = data.astype("string").apply(
        lambda col: col.str.strip()
        .isin(["0", "0.0"]).sum()
    )

    _, _, valid_coords = validate_coordinates(data)

    return {
        "records": len(data),
        "columns": len(data.columns),
        "null_cells": int(data.isna().sum().sum()),
        "zero_placeholder_candidates": int(zeros.sum()),
        "exact_duplicates": int(data.duplicated().sum()),
        "duplicate_serial_numbers": int(
            data["Sr_No"].duplicated().sum()
        ),
        "potential_duplicate_hospitals": int(
            data.duplicated(
                subset=["Hospital_Name", "State", "District"]
            ).sum()
        ),
        "valid_coordinate_pairs": int(valid_coords.sum()),
        "missing_or_invalid_coordinates": int(
            (~valid_coords).sum()
        ),
        "positive_numeric_bed_values": int(beds.gt(0).sum()),
        "zero_bed_values": int(beds.eq(0).sum()),
        "missing_or_non_numeric_beds": int(beds.isna().sum()),
    }


def main():
    print("Loading hospital dataset...")

    if not DATASET.is_file():
        raise FileNotFoundError(DATASET)

    df = pd.read_csv(DATASET, low_memory=False)

    missing_columns = REQUIRED_COLUMNS - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    if df.empty:
        raise ValueError("Dataset is empty")

    print("Schema validation passed")

    # National analysis
    national_report = analyze_quality(df)

    # Maharashtra filtering
    mh_df = df[
        normalize(df["State"])
        .eq("maharashtra")
        .fillna(False)
    ].copy()

    # District filtering
    district_aliases = [
        "aurangabad",
        "chhatrapati sambhajinagar",
        "sambhajinagar",
    ]

    cs_df = mh_df[
        normalize(mh_df["District"]).isin(district_aliases)
    ].copy()

    if mh_df.empty or cs_df.empty:
        raise ValueError("Expected regional records not found")

    # Regional quality reports
    maharashtra_report = analyze_quality(mh_df)
    district_report = analyze_quality(cs_df)

    # Prototype candidate selection
    latitude, longitude, valid_coords = (
        validate_coordinates(cs_df)
    )

    names = normalize(cs_df["Hospital_Name"])

    valid_names = (
        names.notna()
        & names.ne("")
        & ~names.isin(["0", "0.0"])
    ).fillna(False)

    candidates = cs_df[
        valid_names & valid_coords
    ].copy()

    # Aggregate report only
    report = {
        "project": "AarogyaMesh AI",
        "target_district": "Chhatrapati Sambhajinagar",
        "original_district_labels": (
            cs_df["District"].unique().tolist()
        ),
        "national": national_report,
        "maharashtra": maharashtra_report,
        "district": district_report,
        "prototype_candidate_records": len(candidates),
        "candidate_verification_status": "unverified",
        "resource_availability": "synthetic_only",
        "dataset_license_status": "unverified",
    }

    REPORT.parent.mkdir(parents=True, exist_ok=True)

    REPORT.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n===== DATASET ANALYSIS =====")
    print("National Records:", len(df))
    print("Maharashtra Records:", len(mh_df))
    print("District Records:", len(cs_df))
    print("Prototype Candidates:", len(candidates))
    print("Missing or Invalid Coordinates:",
          district_report["missing_or_invalid_coordinates"])
    print("Report:", REPORT)
    print("Analysis completed successfully")


if __name__ == "__main__":
    main()
