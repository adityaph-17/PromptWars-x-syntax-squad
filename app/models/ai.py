"""Phase 3 AI execution tracking and event plan persistence models."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    desc,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class AgentRun(db.Model):
    """Represents one three-agent AI planning execution for an event."""

    __tablename__ = "agent_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed')",
            name="ck_agent_runs_valid_status",
        ),
        CheckConstraint(
            "current_stage IN ('queued', 'mastermind', 'workhorse', 'devils_advocate', 'saving', 'completed', 'failed')",
            name="ck_agent_runs_valid_stage",
        ),
        CheckConstraint("prompt_tokens >= 0", name="ck_agent_runs_prompt_tokens_nonneg"),
        CheckConstraint("completion_tokens >= 0", name="ck_agent_runs_completion_tokens_nonneg"),
        CheckConstraint("total_tokens >= 0", name="ck_agent_runs_total_tokens_nonneg"),
        Index("ix_agent_runs_event_created", "event_id", desc("created_at")),
        Index("ix_agent_runs_status", "status"),
        Index(
            "uq_agent_runs_active_event",
            "event_id",
            unique=True,
            postgresql_where=text("status IN ('pending', 'running')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False,
    )
    triggered_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="pending",
        server_default="pending",
    )
    current_stage: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="queued",
        server_default="queued",
    )
    ai_provider: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="groq",
        server_default="groq",
    )
    ai_model: Mapped[str] = mapped_column(String(120), nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    completion_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    total_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    event = relationship("Event", back_populates="agent_runs")
    logs = relationship(
        "AgentLog",
        back_populates="agent_run",
        cascade="all, delete-orphan",
        order_by="AgentLog.execution_order.asc()",
        passive_deletes=True,
    )
    plan = relationship("EventPlan", back_populates="agent_run", uselist=False)

    def to_dict(self, *, include_logs: bool = False) -> dict[str, object]:
        payload: dict[str, object] = {
            "id": str(self.id),
            "event_id": str(self.event_id),
            "triggered_by_user_id": str(self.triggered_by_user_id),
            "status": self.status,
            "current_stage": self.current_stage,
            "ai_provider": self.ai_provider,
            "ai_model": self.ai_model,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "plan_id": str(self.plan.id) if self.plan else None,
        }
        if include_logs:
            payload["logs"] = [log.to_dict() for log in self.logs]
        return payload


class AgentLog(db.Model):
    """Per-agent execution log storing structured inputs, outputs, tokens, and errors."""

    __tablename__ = "agent_logs"
    __table_args__ = (
        CheckConstraint(
            "agent_role IN ('mastermind', 'workhorse', 'devils_advocate')",
            name="ck_agent_logs_valid_role",
        ),
        CheckConstraint(
            "status IN ('success', 'validation_error', 'timeout', 'rate_limited', 'auth_error', 'api_error')",
            name="ck_agent_logs_valid_status",
        ),
        CheckConstraint("execution_order BETWEEN 1 AND 3", name="ck_agent_logs_order_range"),
        Index("ix_agent_logs_run_order", "agent_run_id", "execution_order"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    agent_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    agent_role: Mapped[str] = mapped_column(String(30), nullable=False)
    execution_order: Mapped[int] = mapped_column(Integer, nullable=False)
    api_key_slot: Mapped[str] = mapped_column(String(30), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    input_payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    output_payload: Mapped[dict] = mapped_column(JSONB, nullable=True)
    raw_response_excerpt: Mapped[str] = mapped_column(Text, nullable=True)
    error_detail: Mapped[str] = mapped_column(Text, nullable=True)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    prompt_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    completion_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    total_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    agent_run = relationship("AgentRun", back_populates="logs")

    def to_dict(self) -> dict[str, object]:
        return {
            "id": str(self.id),
            "agent_run_id": str(self.agent_run_id),
            "agent_role": self.agent_role,
            "execution_order": self.execution_order,
            "api_key_slot": self.api_key_slot,
            "prompt_version": self.prompt_version,
            "status": self.status,
            "input_payload": self.input_payload,
            "output_payload": self.output_payload,
            "raw_response_excerpt": self.raw_response_excerpt,
            "error_detail": self.error_detail,
            "latency_ms": self.latency_ms,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class EventPlan(db.Model):
    """Versioned structured AI plan result for an event (awaiting Phase 4 verification)."""

    __tablename__ = "event_plans"
    __table_args__ = (
        UniqueConstraint("event_id", "version_number", name="uq_event_plans_event_version"),
        CheckConstraint("version_number >= 1", name="ck_event_plans_version_positive"),
        CheckConstraint(
            "status IN ('draft', 'needs_review', 'verified', 'approved', 'superseded')",
            name="ck_event_plans_valid_status",
        ),
        CheckConstraint("total_estimated_cost >= 0", name="ck_event_plans_cost_nonneg"),
        Index("ix_event_plans_event_version", "event_id", desc("version_number")),
        Index(
            "uq_event_plans_current_event",
            "event_id",
            unique=True,
            postgresql_where=text("is_current = true"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False,
    )
    agent_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="draft",
        server_default="draft",
    )
    is_current: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    ai_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    strategy_summary: Mapped[str] = mapped_column(Text, nullable=False)
    total_estimated_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0.00",
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="USD",
        server_default="USD",
    )
    mastermind_output: Mapped[dict] = mapped_column(JSONB, nullable=False)
    workhorse_output: Mapped[dict] = mapped_column(JSONB, nullable=False)
    devils_advocate_output: Mapped[dict] = mapped_column(JSONB, nullable=False)
    schedule_items: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    budget_items: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    checklist_tasks: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    review_issues: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    event = relationship("Event", back_populates="plans")
    agent_run = relationship("AgentRun", back_populates="plan")

    @property
    def has_critical_issues(self) -> bool:
        return any(
            str(issue.get("severity") or "").lower() == "critical"
            for issue in (self.review_issues or [])
        )

    @property
    def approvable(self) -> bool:
        from app.services.planning_checks import is_plan_approvable

        ok, _ = is_plan_approvable(
            ai_verified=bool(self.ai_verified),
            review_issues=list(self.review_issues or []),
        )
        return ok

    def to_dict(self, include_outputs: bool = True) -> dict[str, object]:
        payload: dict[str, object] = {
            "id": str(self.id),
            "event_id": str(self.event_id),
            "agent_run_id": str(self.agent_run_id) if self.agent_run_id else None,
            "created_by_user_id": str(self.created_by_user_id),
            "version_number": self.version_number,
            "status": self.status,
            "is_current": self.is_current,
            "ai_verified": self.ai_verified,
            "has_critical_issues": self.has_critical_issues,
            "approvable": self.approvable,
            "strategy_summary": self.strategy_summary,
            "total_estimated_cost": f"{Decimal(self.total_estimated_cost):.2f}",
            "currency": self.currency,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_outputs:
            payload.update(
                {
                    "mastermind_output": self.mastermind_output,
                    "workhorse_output": self.workhorse_output,
                    "devils_advocate_output": self.devils_advocate_output,
                    "schedule_items": self.schedule_items,
                    "budget_items": self.budget_items,
                    "checklist_tasks": self.checklist_tasks,
                    "review_issues": self.review_issues,
                }
            )
        return payload
