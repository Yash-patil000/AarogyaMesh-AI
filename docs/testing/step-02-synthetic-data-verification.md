# Step 2 Verification Guide — Synthetic Dataset Generator & Validation

## 1. Verification Commands

Run from `D:\Devops-Project\AarogyaMesh-AI`:

```powershell
# 1. Verify pinned dependency integrity inside backend virtual environment
.\backend\.venv\Scripts\python.exe -m pip check

# 2. Generate and validate synthetic Chhatrapati Sambhajinagar datasets
.\backend\.venv\Scripts\python.exe backend\scripts\generate_synthetic_data.py

# 3. Execute automated pytest validation suite
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_synthetic_data.py -v
```

## 2. Expected Outputs

- `pip check`: `No broken requirements found.`
- `generate_synthetic_data.py`:
  - `Fictional Facilities: 14`
  - `Distinct Localities: 14`
  - `Status Breakdown: {'depleted': 1, 'operational': 11, 'strained': 2}`
  - `Validation Passed: True`
- `pytest`: `7 passed` covering seed reproducibility, validation rules, out-of-bounds coordinate rejection, capacity bound checks, duplicate detection, governance flags, and JSON artifact creation.

## 3. Screenshot Checklist

Capture and store/verify the following evidence for project reporting:
1. Terminal output of `python -m pip check` showing zero dependency conflicts.
2. Terminal output of `generate_synthetic_data.py` showing 14 fictional facilities and `Validation Passed: True`.
3. Terminal output of `pytest backend\tests\test_synthetic_data.py -v` showing all 7 tests passing.
4. Preview of `data/synthetic/fictional_facilities.json` and `data/synthetic/synthetic_resources.json` demonstrating separated directory vs. synthetic structure and simulation-only notices.

## 4. Git Commit Commands (Run After Review)

```powershell
git status
git add .gitignore backend/ frontend/ data/synthetic/ docs/
git commit -m "feat: add Step 1 skeleton and Step 2 synthetic dataset generator with validation tests"
```
