"""SQLAlchemy 2.0 engine, connection pooling, and transaction session management."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
import ctypes.util
import os
from pathlib import Path

from sqlalchemy import Engine, MetaData, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import Settings, get_settings

DEFAULT_WINDOWS_POSTGRES_BIN = r"C:\Program Files\PostgreSQL\16\bin"
_WINDOWS_DLL_DIRS: list[object] = []


def configure_windows_libpq(postgres_bin_dir: str | None = None) -> None:
    """Ensure signed PostgreSQL libpq.dll is discoverable on Windows without touching global PATH.

    No-op on Linux, macOS, and containerized deployments.
    """
    if os.name != "nt":
        return

    # Respect an already-discoverable libpq on the current process PATH
    if ctypes.util.find_library("libpq") is not None:
        return

    candidate = Path(
        postgres_bin_dir
        or os.getenv("POSTGRES_BIN_DIR")
        or DEFAULT_WINDOWS_POSTGRES_BIN
    )
    if candidate.is_dir() and (candidate / "libpq.dll").is_file():
        candidate_str = str(candidate)
        current_path = os.environ.get("PATH", "")
        if candidate_str.lower() not in current_path.lower():
            os.environ["PATH"] = f"{candidate_str};{current_path}"
        if hasattr(os, "add_dll_directory"):
            _WINDOWS_DLL_DIRS.append(os.add_dll_directory(candidate_str))


configure_windows_libpq()

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Declarative base with deterministic constraint naming conventions."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def build_engine(settings: Settings | None = None) -> Engine:
    """Create a pooled SQLAlchemy engine using the Psycopg 3 driver."""
    cfg = settings or get_settings()
    configure_windows_libpq(cfg.postgres_bin_dir)
    return create_engine(
        cfg.database_url,
        echo=cfg.db_echo,
        pool_pre_ping=True,
        pool_size=cfg.db_pool_size,
        max_overflow=cfg.db_max_overflow,
        pool_timeout=cfg.db_pool_timeout,
        pool_recycle=cfg.db_pool_recycle,
        future=True,
    )


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a session factory configured with explicit transaction control."""
    return sessionmaker(
        bind=engine,
        class_=Session,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )


@contextmanager
def session_scope(
    session_factory: sessionmaker[Session],
) -> Generator[Session, None, None]:
    """Provide a transactional scope with automatic rollback on failure."""
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_database_connectivity(engine: Engine) -> dict[str, str]:
    """Verify live PostgreSQL connectivity and return server version details."""
    with engine.connect() as conn:
        ping = conn.execute(text("SELECT 1")).scalar_one()
        version = conn.execute(text("SELECT version()")).scalar_one()
    return {
        "status": "connected" if ping == 1 else "error",
        "server_version": str(version),
    }


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    """Lazily initialize and return the shared SQLAlchemy engine."""
    global _engine
    if _engine is None:
        _engine = build_engine()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Lazily initialize and return the shared session factory."""
    global _session_factory
    if _session_factory is None:
        _session_factory = build_session_factory(get_engine())
    return _session_factory


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session with rollback protection."""
    factory = get_session_factory()
    session = factory()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
