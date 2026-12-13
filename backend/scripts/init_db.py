"""Reproducible PostgreSQL schema initialization for AarogyaMesh AI."""

from __future__ import annotations

from pathlib import Path
import sys

from sqlalchemy import Engine, func, inspect, select, text

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.core.database import (  # noqa: E402
    Base,
    build_engine,
    build_session_factory,
    check_database_connectivity,
    session_scope,
)
from app.models import SchemaVersion  # noqa: E402

CURRENT_SCHEMA_VERSION = "v1.1.0"
CURRENT_SCHEMA_DESCRIPTION = (
    "Updated reasoning_mode CHECK constraints to include 'gemini_langgraph' "
    "for Step 5 LangGraph + Gemini agent execution."
)

MIGRATION_V1_0_0_DESCRIPTION = (
    "Initial PostgreSQL schema for fictional facilities, synthetic resources, "
    "requests, reassessment history, agent execution logs, and activity logs."
)


def _apply_v1_1_0_reasoning_mode_migration(engine: Engine) -> None:
    """Idempotently widen reasoning_mode CHECK constraints on existing databases."""
    statements = (
        "ALTER TABLE resource_requests DROP CONSTRAINT IF EXISTS ck_resource_requests_request_reasoning_mode_enum",
        "ALTER TABLE resource_requests ADD CONSTRAINT ck_resource_requests_request_reasoning_mode_enum "
        "CHECK (reasoning_mode IN ('gemini_langgraph', 'gemini', 'deterministic_fallback'))",
        "ALTER TABLE reassessment_history DROP CONSTRAINT IF EXISTS ck_reassessment_history_reassessment_reasoning_mode_enum",
        "ALTER TABLE reassessment_history ADD CONSTRAINT ck_reassessment_history_reassessment_reasoning_mode_enum "
        "CHECK (reasoning_mode IN ('gemini_langgraph', 'gemini', 'deterministic_fallback'))",
        "ALTER TABLE agent_execution_logs DROP CONSTRAINT IF EXISTS ck_agent_execution_logs_agent_log_reasoning_mode_enum",
        "ALTER TABLE agent_execution_logs ADD CONSTRAINT ck_agent_execution_logs_agent_log_reasoning_mode_enum "
        "CHECK (reasoning_mode IN ('gemini_langgraph', 'gemini', 'deterministic_fallback'))",
    )
    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))


def initialize_schema(engine: Engine) -> dict[str, object]:
    """Create all SQLAlchemy-managed tables idempotently and record schema version."""
    conn_info = check_database_connectivity(engine)
    Base.metadata.create_all(bind=engine)
    _apply_v1_1_0_reasoning_mode_migration(engine)

    session_factory = build_session_factory(engine)
    with session_scope(session_factory) as session:
        if session.get(SchemaVersion, "v1.0.0") is None:
            session.add(
                SchemaVersion(
                    version="v1.0.0",
                    description=MIGRATION_V1_0_0_DESCRIPTION,
                )
            )
        existing_version = session.get(SchemaVersion, CURRENT_SCHEMA_VERSION)
        if existing_version is None:
            session.add(
                SchemaVersion(
                    version=CURRENT_SCHEMA_VERSION,
                    description=CURRENT_SCHEMA_DESCRIPTION,
                )
            )
            version_status = "registered"
        else:
            version_status = "already_present"

        total_versions = session.scalar(select(func.count()).select_from(SchemaVersion))

    inspector = inspect(engine)
    tables = sorted(inspector.get_table_names())
    return {
        "database_status": conn_info["status"],
        "server_version": conn_info["server_version"],
        "schema_version": CURRENT_SCHEMA_VERSION,
        "version_status": version_status,
        "schema_versions_count": int(total_versions or 0),
        "tables": tables,
    }


def main() -> None:
    settings = get_settings()
    engine = build_engine(settings)
    result = initialize_schema(engine)
    print("===== DATABASE SCHEMA INITIALIZATION =====")
    print(f"Target Database: {settings.safe_database_target}")
    print(f"Connectivity: {result['database_status']}")
    print(f"PostgreSQL Version: {result['server_version']}")
    print(f"Schema Version: {result['schema_version']} ({result['version_status']})")
    print(f"Tables ({len(result['tables'])}): {', '.join(result['tables'])}")


if __name__ == "__main__":
    main()
