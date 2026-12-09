"""Event ORM model for Phase 2 Event Management."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class Event(db.Model):
    """User-owned event record aligned with PROJECT_PLAN.md Section 6.3."""

    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("end_at > start_at", name="ck_events_end_after_start"),
        CheckConstraint("guest_count > 0", name="ck_events_guest_count_positive"),
        CheckConstraint("budget_total > 0", name="ck_events_budget_positive"),
        CheckConstraint(
            "status IN ('draft', 'planning', 'planned', 'archived')",
            name="ck_events_valid_status",
        ),
        Index("ix_events_owner_user_id", "owner_user_id"),
        Index("ix_events_start_at", "start_at"),
        Index("ix_events_owner_start", "owner_user_id", "start_at"),
        Index(
            "ix_events_owner_unique_title_start",
            "owner_user_id",
            func.lower(text("title")),
            "start_at",
            unique=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default="",
    )
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    end_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    timezone: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="UTC",
        server_default="UTC",
    )
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    guest_count: Mapped[int] = mapped_column(Integer, nullable=False)
    budget_total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="USD",
        server_default="USD",
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="draft",
        server_default="draft",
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

    owner = relationship("User", back_populates="events")
    agent_runs = relationship(
        "AgentRun",
        back_populates="event",
        cascade="all, delete-orphan",
        order_by="AgentRun.created_at.desc()",
        passive_deletes=True,
    )
    plans = relationship(
        "EventPlan",
        back_populates="event",
        cascade="all, delete-orphan",
        order_by="EventPlan.version_number.desc()",
        passive_deletes=True,
    )

    @property
    def duration_minutes(self) -> int:
        """Return positive event duration in whole minutes."""
        delta = self.end_at - self.start_at
        return max(1, int(delta.total_seconds() // 60))

    @property
    def local_start(self) -> datetime:
        """Return start_at converted into the event's configured IANA timezone."""
        return self.start_at.astimezone(ZoneInfo(self.timezone or "UTC"))

    @property
    def local_end(self) -> datetime:
        """Return end_at converted into the event's configured IANA timezone."""
        return self.end_at.astimezone(ZoneInfo(self.timezone or "UTC"))

    def to_dict(self) -> dict[str, object]:
        """Serialize event fields cleanly for JSON API responses and templates."""
        local_start_dt = self.local_start
        local_end_dt = self.local_end
        return {
            "id": str(self.id),
            "owner_user_id": str(self.owner_user_id),
            "title": self.title,
            "description": self.description,
            "event_type": self.event_type,
            "event_date": local_start_dt.strftime("%Y-%m-%d"),
            "end_date": local_end_dt.strftime("%Y-%m-%d"),
            "start_time": local_start_dt.strftime("%H:%M"),
            "end_time": local_end_dt.strftime("%H:%M"),
            "start_at": self.start_at.isoformat(),
            "end_at": self.end_at.isoformat(),
            "duration_minutes": self.duration_minutes,
            "timezone": self.timezone,
            "location": self.location,
            "guest_count": self.guest_count,
            "budget_total": f"{Decimal(self.budget_total):.2f}",
            "currency": self.currency,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<Event id={self.id} owner={self.owner_user_id}>"
