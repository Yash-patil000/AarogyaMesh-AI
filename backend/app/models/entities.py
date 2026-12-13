"""SQLAlchemy 2.0 ORM models enforcing AarogyaMesh AI schema and constraints."""

from __future__ import annotations

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class SchemaVersion(Base):
    """Tracks applied database schema versions for reproducible initialization."""

    __tablename__ = "schema_versions"

    version: Mapped[str] = mapped_column(String(32), primary_key=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    applied_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class FictionalFacility(Base):
    """Static directory record for a fictional Chhatrapati Sambhajinagar facility."""

    __tablename__ = "fictional_facilities"
    __table_args__ = (
        UniqueConstraint("name", "locality", name="uq_facility_name_locality"),
        UniqueConstraint("latitude", "longitude", name="uq_facility_coordinates"),
        CheckConstraint(
            "district_normalized = 'Chhatrapati Sambhajinagar'",
            name="district_normalized_valid",
        ),
        CheckConstraint(
            "latitude >= 19.75 AND latitude <= 19.98",
            name="latitude_bounds",
        ),
        CheckConstraint(
            "longitude >= 75.15 AND longitude <= 75.48",
            name="longitude_bounds",
        ),
        CheckConstraint(
            "verification_status = 'fictional_demo'",
            name="verification_status_fictional",
        ),
        CheckConstraint("is_fictional IS TRUE", name="must_be_fictional"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    facility_code: Mapped[str] = mapped_column(
        String(32), nullable=False, unique=True, index=True
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    locality: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    district_normalized: Mapped[str] = mapped_column(
        String(80), nullable=False, default="Chhatrapati Sambhajinagar"
    )
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    facility_tier: Mapped[str] = mapped_column(String(64), nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="fictional_demo"
    )
    is_fictional: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    synthetic_resource: Mapped[SyntheticResource | None] = relationship(
        back_populates="facility",
        uselist=False,
        cascade="all, delete-orphan",
    )
    recommended_requests: Mapped[list[ResourceRequest]] = relationship(
        back_populates="recommended_facility"
    )


class SyntheticResource(Base):
    """Mutable synthetic resource availability separated from directory identity."""

    __tablename__ = "synthetic_resources"
    __table_args__ = (
        CheckConstraint("icu_beds_total >= 0", name="icu_total_nonneg"),
        CheckConstraint(
            "icu_beds_available >= 0 AND icu_beds_available <= icu_beds_total",
            name="icu_avail_bounds",
        ),
        CheckConstraint("general_beds_total >= 0", name="general_total_nonneg"),
        CheckConstraint(
            "general_beds_available >= 0 AND general_beds_available <= general_beds_total",
            name="general_avail_bounds",
        ),
        CheckConstraint("oxygen_units_total >= 0", name="oxygen_total_nonneg"),
        CheckConstraint(
            "oxygen_units_available >= 0 AND oxygen_units_available <= oxygen_units_total",
            name="oxygen_avail_bounds",
        ),
        CheckConstraint(
            "baseline_icu_available >= 0 AND baseline_icu_available <= icu_beds_total",
            name="baseline_icu_bounds",
        ),
        CheckConstraint(
            "baseline_general_available >= 0 AND baseline_general_available <= general_beds_total",
            name="baseline_general_bounds",
        ),
        CheckConstraint(
            "baseline_oxygen_available >= 0 AND baseline_oxygen_available <= oxygen_units_total",
            name="baseline_oxygen_bounds",
        ),
        CheckConstraint(
            "operational_status IN ('operational', 'strained', 'depleted')",
            name="operational_status_enum",
        ),
        CheckConstraint("is_synthetic IS TRUE", name="must_be_synthetic"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fictional_facilities.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    icu_beds_total: Mapped[int] = mapped_column(Integer, nullable=False)
    icu_beds_available: Mapped[int] = mapped_column(Integer, nullable=False)
    general_beds_total: Mapped[int] = mapped_column(Integer, nullable=False)
    general_beds_available: Mapped[int] = mapped_column(Integer, nullable=False)
    oxygen_units_total: Mapped[int] = mapped_column(Integer, nullable=False)
    oxygen_units_available: Mapped[int] = mapped_column(Integer, nullable=False)
    baseline_icu_available: Mapped[int] = mapped_column(Integer, nullable=False)
    baseline_general_available: Mapped[int] = mapped_column(Integer, nullable=False)
    baseline_oxygen_available: Mapped[int] = mapped_column(Integer, nullable=False)
    operational_status: Mapped[str] = mapped_column(
        String(24), nullable=False, index=True
    )
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    facility: Mapped[FictionalFacility] = relationship(
        back_populates="synthetic_resource"
    )


class ResourceRequest(Base):
    """Simulated natural-language request and active facility recommendation."""

    __tablename__ = "resource_requests"
    __table_args__ = (
        CheckConstraint("req_icu_beds >= 0", name="req_icu_nonneg"),
        CheckConstraint("req_general_beds >= 0", name="req_general_nonneg"),
        CheckConstraint("req_oxygen_units >= 0", name="req_oxygen_nonneg"),
        CheckConstraint(
            "(req_icu_beds + req_general_beds + req_oxygen_units) > 0",
            name="req_at_least_one_resource",
        ),
        CheckConstraint(
            "reasoning_mode IN ('gemini_langgraph', 'gemini', 'deterministic_fallback')",
            name="request_reasoning_mode_enum",
        ),
        CheckConstraint(
            "status IN ('active', 'reassessed', 'unfulfilled')",
            name="request_status_enum",
        ),
        CheckConstraint("reassessment_count >= 0", name="reassessment_count_nonneg"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    raw_query: Mapped[str] = mapped_column(Text, nullable=False)
    origin_locality: Mapped[str] = mapped_column(String(120), nullable=False)
    origin_lat: Mapped[float] = mapped_column(Float, nullable=False)
    origin_lng: Mapped[float] = mapped_column(Float, nullable=False)
    req_icu_beds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    req_general_beds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    req_oxygen_units: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    recommended_facility_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fictional_facilities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    alternative_facilities: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    reasoning_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    fallback_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="active", index=True
    )
    reassessment_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    recommended_facility: Mapped[FictionalFacility | None] = relationship(
        back_populates="recommended_requests"
    )
    execution_logs: Mapped[list[AgentExecutionLog]] = relationship(
        back_populates="request",
        cascade="all, delete-orphan",
    )
    reassessments: Mapped[list[ReassessmentHistory]] = relationship(
        back_populates="request",
        cascade="all, delete-orphan",
    )


class ReassessmentHistory(Base):
    """Audit trail of autonomous facility transitions when synthetic capacity drops."""

    __tablename__ = "reassessment_history"
    __table_args__ = (
        CheckConstraint(
            "reasoning_mode IN ('gemini_langgraph', 'gemini', 'deterministic_fallback')",
            name="reassessment_reasoning_mode_enum",
        ),
        Index("ix_reassessment_request_created", "request_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resource_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    trigger_facility_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fictional_facilities.id", ondelete="SET NULL"),
        nullable=True,
    )
    previous_facility_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fictional_facilities.id", ondelete="SET NULL"),
        nullable=True,
    )
    new_facility_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fictional_facilities.id", ondelete="SET NULL"),
        nullable=True,
    )
    trigger_reason: Mapped[str] = mapped_column(Text, nullable=False)
    reasoning_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )

    request: Mapped[ResourceRequest] = relationship(back_populates="reassessments")


class AgentExecutionLog(Base):
    """Bounded LangGraph execution step trace for explainability and auditing."""

    __tablename__ = "agent_execution_logs"
    __table_args__ = (
        CheckConstraint("run_sequence >= 1", name="run_sequence_positive"),
        CheckConstraint("duration_ms >= 0", name="duration_nonneg"),
        CheckConstraint(
            "trigger_type IN ('initial_request', 'autonomous_reassessment')",
            name="trigger_type_enum",
        ),
        CheckConstraint(
            "reasoning_mode IN ('gemini_langgraph', 'gemini', 'deterministic_fallback')",
            name="agent_log_reasoning_mode_enum",
        ),
        Index(
            "ix_agent_logs_request_seq_created",
            "request_id",
            "run_sequence",
            "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resource_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    run_sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    trigger_type: Mapped[str] = mapped_column(String(32), nullable=False)
    step_name: Mapped[str] = mapped_column(String(80), nullable=False)
    tool_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    step_input: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    step_output: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    reasoning_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    request: Mapped[ResourceRequest] = relationship(back_populates="execution_logs")


class ActivityLog(Base):
    """Application, simulation mutation, and reassessment audit event log."""

    __tablename__ = "activity_logs"
    __table_args__ = (
        CheckConstraint(
            "severity IN ('info', 'warning', 'critical')",
            name="activity_severity_enum",
        ),
        Index("ix_activity_logs_created_event", "created_at", "event_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="info")
    facility_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fictional_facilities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    request_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resource_requests.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )
