"""Pydantic validation schemas."""

from app.schemas.ai import (
    DevilsAdvocateIssue,
    DevilsAdvocateOutput,
    MastermindCategory,
    MastermindDependency,
    MastermindOutput,
    WorkhorseBudgetItem,
    WorkhorseChecklistTask,
    WorkhorseOutput,
    WorkhorseResourceRequirement,
    WorkhorseScheduleItem,
)
from app.schemas.auth import (
    LoginInput,
    PasswordChangeInput,
    ProfileUpdateInput,
    RegisterInput,
    format_pydantic_errors,
)
from app.schemas.event import (
    EVENT_TYPE_LABELS,
    EVENT_TYPES,
    EventCreateInput,
    EventPatchInput,
    EventUpdateInput,
)

__all__ = [
    "DevilsAdvocateIssue",
    "DevilsAdvocateOutput",
    "EVENT_TYPES",
    "EVENT_TYPE_LABELS",
    "EventCreateInput",
    "EventPatchInput",
    "EventUpdateInput",
    "LoginInput",
    "MastermindCategory",
    "MastermindDependency",
    "MastermindOutput",
    "PasswordChangeInput",
    "ProfileUpdateInput",
    "RegisterInput",
    "WorkhorseBudgetItem",
    "WorkhorseChecklistTask",
    "WorkhorseOutput",
    "WorkhorseResourceRequirement",
    "WorkhorseScheduleItem",
    "format_pydantic_errors",
]
