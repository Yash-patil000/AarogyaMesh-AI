# Step 3 Verification Guide — PostgreSQL Schema & Idempotent Seeder

## 1. Execution Commands

Run from `D:\Devops-Project\AarogyaMesh-AI`:

```powershell
# 1. Initialize PostgreSQL schema idempotently
.\backend\.venv\Scripts\python.exe backend\scripts\init_db.py

# 2. Run idempotent seeder (First Run - inserts 14 facilities & resources)
.\backend\.venv\Scripts\python.exe backend\scripts\seed_db.py

# 3. Run idempotent seeder again (Second Run - skips 14, preserves 14)
.\backend\.venv\Scripts\python.exe backend\scripts\seed_db.py

# 4. Run full Step 2 + Step 3 automated pytest suite
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\ -v
```

## 2. Observed Verification Outputs

- **`init_db.py`:**
  - `Target Database: 127.0.0.1:5432/aarogyamesh_db`
  - `Connectivity: connected`
  - `PostgreSQL Version: PostgreSQL 16.16, compiled by Visual C++ build 1944, 64-bit`
  - `Schema Version: v1.0.0 (registered)`
  - `Tables (7): activity_logs, agent_execution_logs, fictional_facilities, reassessment_history, resource_requests, schema_versions, synthetic_resources`
- **`seed_db.py` (Run 1):**
  - `Facilities: inserted=14, skipped=0`
  - `Resources: inserted=14, preserved=0`
  - `DB Aggregate Totals: {'facility_count': 14, 'icu_beds_total': 141, 'icu_beds_available': 62, 'general_beds_total': 620, 'general_beds_available': 356, 'oxygen_units_total': 383, 'oxygen_units_available': 196}`
- **`seed_db.py` (Run 2):**
  - `Facilities: inserted=0, skipped=14`
  - `Resources: inserted=0, preserved=14`
  - `DB Aggregate Totals` unchanged (`14` facilities, `62/141` ICU, `356/620` general, `196/383` oxygen).

## 3. Troubleshooting Guide

| Error | Cause | Resolution |
|---|---|---|
| `ValidationError: database_url Field required` | Missing `backend/.env` or `DATABASE_URL` | Copy `backend\.env.example` to `backend\.env` and set local `DATABASE_URL` |
| `password authentication failed for user "aarogyamesh_user"` | Password mismatch or role not granted `LOGIN` | Verify SCRAM-SHA-256 password in PostgreSQL matches `backend/.env` |
| `permission denied for schema public` | PostgreSQL 15/16 restricts `public` schema `CREATE` to owner | Grant database ownership or `GRANT ALL ON SCHEMA public TO aarogyamesh_user;` |
| `connection to server at "127.0.0.1", port 5432 failed` | PostgreSQL service stopped | Start Windows service `postgresql-x64-16` |

## 4. Screenshot Checklist

1. Terminal output of `init_db.py` showing PostgreSQL 16.16 connectivity and all 7 created tables.
2. Terminal output of two consecutive `seed_db.py` runs showing `inserted=14` on run 1 and `inserted=0, skipped=14, preserved=14` on run 2.
3. Terminal output of `pytest backend\tests\ -v` showing all Step 2 and Step 3 tests passing.
4. Optional `psql` query screenshot (`SELECT COUNT(*) FROM fictional_facilities;`) verifying 14 rows in `aarogyamesh_db`.

## 5. Suggested Git Commit Commands

```powershell
git status
git add backend/app/core/ backend/app/models/ backend/scripts/init_db.py backend/scripts/seed_db.py backend/tests/test_database_schema.py docs/
git commit -m "feat: implement Step 3 PostgreSQL schema, SQLAlchemy models, and idempotent seeder"
```
