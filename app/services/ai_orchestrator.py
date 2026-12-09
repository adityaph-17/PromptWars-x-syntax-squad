"""Orchestration service executing Mastermind -> Workhorse -> Devil's Advocate."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Mapping

from flask import current_app
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.ai.agents import (
    DEVILS_ADVOCATE_AGENT,
    MASTERMIND_AGENT,
    WORKHORSE_AGENT,
    DevilsAdvocateAgent,
    MastermindAgent,
    WorkhorseAgent,
)
from app.ai.client import (
    AIAuthenticationError,
    AIConfigurationError,
    AIError,
    AIInvocationResult,
    AIProviderError,
    AIQuotaExceededError,
    AIRateLimitError,
    AITimeoutError,
    AITokenLimitError,
    AIValidationError,
    GroqClient,
)
from app.extensions import db
from app.logging_config import redact_sensitive_text
from app.models.ai import AgentLog, AgentRun, EventPlan
from app.models.event import Event
from app.services.event_service import get_user_event
from app.services.planning_checks import (
    evaluate_plan_consistency,
    merge_review_issues,
)


class OrchestratorError(Exception):
    """Base orchestration exception."""


class DuplicateAgentRunError(OrchestratorError):
    """Raised when an event already has a pending or running AI workflow execution."""


class AgentRunNotFoundError(OrchestratorError):
    """Raised when an agent run does not exist or does not belong to the user."""


class EventPlanNotFoundError(OrchestratorError):
    """Raised when an event plan does not exist or does not belong to the user."""


@dataclass(frozen=True)
class OrchestrationOutcome:
    """Result returned after executing or failing an Agent Trio run."""

    run: AgentRun
    plan: EventPlan | None
    error: AIError | None = None

    @property
    def succeeded(self) -> bool:
        return self.error is None and self.run.status == "completed" and self.plan is not None


def _parse_uuid(raw_id: str | uuid.UUID, exc_cls: type[OrchestratorError], message: str) -> uuid.UUID:
    if isinstance(raw_id, uuid.UUID):
        return raw_id
    try:
        return uuid.UUID(str(raw_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise exc_cls(message) from exc


def resolve_agent_api_keys(config: Mapping[str, Any] | None = None) -> dict[str, str]:
    """Read the three dedicated Groq API key slots from app config without exposing values."""
    cfg = config if config is not None else current_app.config
    return {
        "mastermind": str(cfg.get("GROQ_API_KEY_1") or "").strip(),
        "workhorse": str(cfg.get("GROQ_API_KEY_2") or "").strip(),
        "devils_advocate": str(cfg.get("GROQ_API_KEY_3") or "").strip(),
    }


def build_groq_client_from_config(
    config: Mapping[str, Any] | None = None,
    *,
    client_factory: Callable[..., Any] | None = None,
    sleep_fn: Callable[[float], None] | None = None,
) -> GroqClient:
    """Construct the shared GroqClient from Flask configuration."""
    cfg = config if config is not None else current_app.config
    return GroqClient(
        model=str(cfg.get("GROQ_MODEL") or "").strip(),
        timeout=float(cfg.get("GROQ_TIMEOUT", 60.0)),
        max_retries=int(cfg.get("GROQ_MAX_RETRIES", 3)),
        retry_max_wait_seconds=float(cfg.get("GROQ_MAX_RETRY_WAIT", 25.0)),
        max_completion_tokens=int(cfg.get("GROQ_MAX_COMPLETION_TOKENS", 4096)),
        client_factory=client_factory,
        sleep_fn=sleep_fn,
    )


def map_ai_error_to_http(error: AIError) -> tuple[str, int]:
    """Map an AIError subclass to a safe REST API error code and HTTP status."""
    if isinstance(error, AIConfigurationError):
        return "AI_NOT_CONFIGURED", 503
    if isinstance(error, AIAuthenticationError):
        return "AI_AUTH_FAILED", 503
    if isinstance(error, AITimeoutError):
        return "AI_TIMEOUT", 504
    if isinstance(error, AIQuotaExceededError):
        return "AI_QUOTA_EXHAUSTED", 429
    if isinstance(error, AIRateLimitError):
        return "AI_RATE_LIMITED", 429
    if isinstance(error, AITokenLimitError):
        return "AI_TOKEN_LIMIT_REACHED", 502
    if isinstance(error, AIValidationError):
        return "AI_INVALID_OUTPUT", 502
    if isinstance(error, AIProviderError):
        return "AI_PROVIDER_ERROR", 502
    return "AI_EXECUTION_FAILED", 502


def _pace_between_stages(
    client: GroqClient,
    previous_result: AIInvocationResult[Any],
    *,
    min_required_tokens: int = 3200,
) -> None:
    """Proactively pause when Groq rate-limit headers show the TPM window is nearly full."""
    remaining = previous_result.rate_limit_remaining_tokens
    reset_s = previous_result.rate_limit_reset_seconds
    if remaining is None or reset_s is None:
        return
    if remaining < min_required_tokens and 0 < reset_s <= client.retry_max_wait_seconds:
        wait_s = min(reset_s + 0.35, client.retry_max_wait_seconds)
        current_app.logger.info(
            "Proactive TPM pacing pause remaining_tokens=%s reset_s=%.2f sleeping=%.2fs",
            remaining,
            reset_s,
            wait_s,
        )
        client.sleep_fn(wait_s)


def _compute_run_lease_seconds(client: GroqClient) -> float:
    """Compute conservative activity lease from timeout + bounded retry settings."""
    stage_budget = (
        ((client.max_retries + 1) * client.timeout)
        + (client.max_retries * client.retry_max_wait_seconds)
        + 120.0
    )
    return max(600.0, stage_budget)


def _latest_run_activity(run: AgentRun) -> datetime | None:
    """Return latest heartbeat timestamp from run start (or creation if pending) or stage logs."""
    candidates: list[datetime] = []
    base_ts = run.started_at or run.created_at
    if base_ts is not None:
        candidates.append(base_ts if base_ts.tzinfo else base_ts.replace(tzinfo=timezone.utc))
    for log in run.logs:
        if log.created_at is not None:
            ts = log.created_at
            candidates.append(ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc))
    return max(candidates) if candidates else None


def _create_initial_run(
    event: Event,
    user_id: uuid.UUID,
    *,
    ai_provider: str,
    client: GroqClient,
) -> AgentRun:
    now = datetime.now(timezone.utc)
    lease_seconds = _compute_run_lease_seconds(client)
    stale_cutoff = now - timedelta(seconds=lease_seconds)

    active_runs = (
        AgentRun.query.filter(
            AgentRun.event_id == event.id,
            AgentRun.status.in_(("pending", "running")),
        )
        .all()
    )
    for active in active_runs:
        last_activity = _latest_run_activity(active)
        if last_activity is not None and last_activity < stale_cutoff:
            # Recover abandoned run rows left when no stage heartbeat occurred within lease window.
            active.status = "failed"
            active.current_stage = "failed"
            active.error_message = "Previous execution exceeded lease window without progress and was closed."
            active.completed_at = now
        else:
            raise DuplicateAgentRunError(
                "An AI planning run is already in progress for this event."
            )
    if active_runs:
        db.session.flush()

    run = AgentRun(
        event_id=event.id,
        triggered_by_user_id=user_id,
        status="running",
        current_stage="mastermind",
        ai_provider=ai_provider,
        ai_model=client.model or "unconfigured",
        started_at=now,
    )
    db.session.add(run)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise DuplicateAgentRunError(
            "An AI planning run is already in progress for this event."
        ) from exc
    return run


def _record_stage_failure(
    *,
    run: AgentRun,
    agent_role: str,
    execution_order: int,
    api_key_slot: str,
    prompt_version: str,
    input_payload: dict[str, Any],
    error: AIError,
    latency_ms: int,
) -> None:
    err_prompt_tokens = max(0, int(getattr(error, "prompt_tokens", 0) or 0))
    err_completion_tokens = max(0, int(getattr(error, "completion_tokens", 0) or 0))
    err_total_tokens = max(0, int(getattr(error, "total_tokens", 0) or (err_prompt_tokens + err_completion_tokens)))

    log_entry = AgentLog(
        agent_run_id=run.id,
        agent_role=agent_role,
        execution_order=execution_order,
        api_key_slot=api_key_slot,
        prompt_version=prompt_version,
        status=error.error_category,
        input_payload=input_payload,
        output_payload=None,
        raw_response_excerpt=error.raw_excerpt,
        error_detail=redact_sensitive_text(str(error)),
        latency_ms=max(0, latency_ms),
        prompt_tokens=err_prompt_tokens,
        completion_tokens=err_completion_tokens,
        total_tokens=err_total_tokens,
    )
    db.session.add(log_entry)
    run.prompt_tokens += err_prompt_tokens
    run.completion_tokens += err_completion_tokens
    run.total_tokens += err_total_tokens
    run.status = "failed"
    run.current_stage = "failed"
    run.error_message = error.user_message
    run.completed_at = datetime.now(timezone.utc)
    db.session.commit()


def _create_versioned_plan(
    *,
    event: Event,
    run: AgentRun,
    user_id: uuid.UUID,
    mastermind_output,
    workhorse_output,
    devils_advocate_output,
) -> EventPlan:
    # Demote previous current plan first so PostgreSQL partial unique index uq_event_plans_current_event holds.
    EventPlan.query.filter(
        EventPlan.event_id == event.id,
        EventPlan.is_current.is_(True),
    ).update({"is_current": False}, synchronize_session=False)
    db.session.flush()

    max_version = (
        db.session.query(func.coalesce(func.max(EventPlan.version_number), 0))
        .filter(EventPlan.event_id == event.id)
        .scalar()
        or 0
    )
    next_version = int(max_version) + 1

    # Merge preserved Devil's Advocate issues with deterministic backend audit findings.
    # Never mark ai_verified=True or status='approved'/'verified' without Phase 4 verification.
    backend_issues = evaluate_plan_consistency(event, workhorse_output)
    merged_issues = merge_review_issues(devils_advocate_output, backend_issues)
    plan_status = (
        "needs_review"
        if devils_advocate_output.review_status == "needs_revision"
        or len(merged_issues) > 0
        else "draft"
    )

    plan = EventPlan(
        event_id=event.id,
        agent_run_id=run.id,
        created_by_user_id=user_id,
        version_number=next_version,
        status=plan_status,
        is_current=True,
        ai_verified=False,
        strategy_summary=mastermind_output.planning_strategy,
        total_estimated_cost=workhorse_output.compute_total_estimated_cost(),
        currency=workhorse_output.currency,
        mastermind_output=mastermind_output.model_dump(mode="json"),
        workhorse_output=workhorse_output.model_dump(mode="json"),
        devils_advocate_output=devils_advocate_output.model_dump(mode="json"),
        schedule_items=[item.model_dump(mode="json") for item in workhorse_output.schedule_items],
        budget_items=[item.model_dump(mode="json") for item in workhorse_output.budget_allocations],
        checklist_tasks=[item.model_dump(mode="json") for item in workhorse_output.checklist_tasks],
        review_issues=merged_issues,
    )
    db.session.add(plan)
    return plan


def _execute_agent_stage(
    *,
    run: AgentRun,
    agent,
    input_payload: dict[str, Any],
    runner: Callable[[], tuple[dict[str, Any], AIInvocationResult[Any]]],
    next_stage: str,
    unexpected_error_message: str,
) -> tuple[AIInvocationResult[Any] | None, AIError | None]:
    """Execute one agent stage, persist its AgentLog, and advance or fail AgentRun."""
    started = time.monotonic()
    try:
        _, result = runner()
    except AIError as exc:
        _record_stage_failure(
            run=run,
            agent_role=agent.definition.role,
            execution_order=agent.definition.execution_order,
            api_key_slot=agent.definition.api_key_slot,
            prompt_version=agent.definition.prompt_version,
            input_payload=input_payload,
            error=exc,
            latency_ms=int((time.monotonic() - started) * 1000),
        )
        return None, exc
    except Exception as exc:
        wrapped = AIProviderError(
            f"Unexpected {agent.definition.display_name} error: {exc}",
            user_message=unexpected_error_message,
        )
        _record_stage_failure(
            run=run,
            agent_role=agent.definition.role,
            execution_order=agent.definition.execution_order,
            api_key_slot=agent.definition.api_key_slot,
            prompt_version=agent.definition.prompt_version,
            input_payload=input_payload,
            error=wrapped,
            latency_ms=int((time.monotonic() - started) * 1000),
        )
        return None, wrapped

    db.session.add(
        AgentLog(
            agent_run_id=run.id,
            agent_role=agent.definition.role,
            execution_order=agent.definition.execution_order,
            api_key_slot=agent.definition.api_key_slot,
            prompt_version=agent.definition.prompt_version,
            status="success",
            input_payload=input_payload,
            output_payload=result.parsed.model_dump(mode="json"),
            raw_response_excerpt=result.raw_excerpt,
            latency_ms=result.latency_ms,
            prompt_tokens=result.prompt_tokens,
            completion_tokens=result.completion_tokens,
            total_tokens=result.total_tokens,
        )
    )
    run.prompt_tokens += result.prompt_tokens
    run.completion_tokens += result.completion_tokens
    run.total_tokens += result.total_tokens
    run.current_stage = next_stage
    db.session.commit()
    return result, None


def run_event_planning(
    event_id: str | uuid.UUID,
    user_id: uuid.UUID,
    *,
    groq_client: GroqClient | None = None,
    api_keys: Mapping[str, str] | None = None,
) -> OrchestrationOutcome:
    """Execute Mastermind -> Workhorse -> Devil's Advocate for an owned event and persist records."""
    event = get_user_event(str(event_id), user_id)

    cfg = current_app.config
    ai_provider = str(cfg.get("AI_PROVIDER") or "groq").strip().lower()
    client = groq_client or build_groq_client_from_config(cfg)
    keys = dict(api_keys) if api_keys is not None else resolve_agent_api_keys(cfg)

    run = _create_initial_run(event, user_id, ai_provider=ai_provider, client=client)

    if ai_provider != "groq":
        err = AIConfigurationError(
            f"Unsupported AI_PROVIDER '{ai_provider}'. Only 'groq' is supported in Phase 3.",
            user_message="Server AI provider configuration is invalid.",
        )
        _record_stage_failure(
            run=run,
            agent_role=MASTERMIND_AGENT.role,
            execution_order=MASTERMIND_AGENT.execution_order,
            api_key_slot=MASTERMIND_AGENT.api_key_slot,
            prompt_version=MASTERMIND_AGENT.prompt_version,
            input_payload={"event_id": str(event.id)},
            error=err,
            latency_ms=0,
        )
        return OrchestrationOutcome(run=run, plan=None, error=err)

    mastermind_agent = MastermindAgent(
        client,
        keys.get("mastermind", ""),
        max_completion_tokens=int(cfg.get("GROQ_MAX_TOKENS_MASTERMIND", 2400)),
    )
    workhorse_agent = WorkhorseAgent(
        client,
        keys.get("workhorse", ""),
        max_completion_tokens=int(cfg.get("GROQ_MAX_TOKENS_WORKHORSE", 4500)),
    )
    devils_agent = DevilsAdvocateAgent(
        client,
        keys.get("devils_advocate", ""),
        max_completion_tokens=int(cfg.get("GROQ_MAX_TOKENS_DEVILS_ADVOCATE", 2600)),
    )

    # Stage 1: Mastermind
    mastermind_res, stage_err = _execute_agent_stage(
        run=run,
        agent=mastermind_agent,
        input_payload=mastermind_agent.build_input(event),
        runner=lambda: mastermind_agent.run(event),
        next_stage="workhorse",
        unexpected_error_message="Mastermind encountered an unexpected error while planning.",
    )
    if stage_err is not None or mastermind_res is None:
        return OrchestrationOutcome(run=run, plan=None, error=stage_err)

    _pace_between_stages(client, mastermind_res, min_required_tokens=3000)

    # Stage 2: Workhorse
    workhorse_res, stage_err = _execute_agent_stage(
        run=run,
        agent=workhorse_agent,
        input_payload=workhorse_agent.build_input(event, mastermind_res.parsed),
        runner=lambda: workhorse_agent.run(event, mastermind_res.parsed),
        next_stage="devils_advocate",
        unexpected_error_message="Workhorse encountered an unexpected error while generating the plan.",
    )
    if stage_err is not None or workhorse_res is None:
        return OrchestrationOutcome(run=run, plan=None, error=stage_err)

    _pace_between_stages(client, workhorse_res, min_required_tokens=3000)

    # Stage 3: Devil's Advocate
    devils_res, stage_err = _execute_agent_stage(
        run=run,
        agent=devils_agent,
        input_payload=devils_agent.build_input(event, mastermind_res.parsed, workhorse_res.parsed),
        runner=lambda: devils_agent.run(event, mastermind_res.parsed, workhorse_res.parsed),
        next_stage="saving",
        unexpected_error_message="Devil's Advocate encountered an unexpected error during review.",
    )
    if stage_err is not None or devils_res is None:
        return OrchestrationOutcome(run=run, plan=None, error=stage_err)

    try:
        plan = _create_versioned_plan(
            event=event,
            run=run,
            user_id=user_id,
            mastermind_output=mastermind_res.parsed,
            workhorse_output=workhorse_res.parsed,
            devils_advocate_output=devils_res.parsed,
        )
        run.status = "completed"
        run.current_stage = "completed"
        run.completed_at = datetime.now(timezone.utc)
        db.session.commit()
    except SQLAlchemyError as exc:
        db.session.rollback()
        err = AIProviderError(
            f"Database error while saving generated plan for event {event.id}: {exc}",
            user_message="Could not save the completed AI plan. Please retry.",
        )
        persisted_run = db.session.get(AgentRun, run.id) or run
        persisted_run.status = "failed"
        persisted_run.current_stage = "failed"
        persisted_run.error_message = err.user_message
        persisted_run.completed_at = datetime.now(timezone.utc)
        db.session.commit()
        return OrchestrationOutcome(run=persisted_run, plan=None, error=err)

    return OrchestrationOutcome(run=run, plan=plan, error=None)


def list_event_agent_runs(event_id: str | uuid.UUID, user_id: uuid.UUID) -> list[AgentRun]:
    """Return newest-first AI workflow runs for an event owned by user_id."""
    event = get_user_event(str(event_id), user_id)
    return (
        AgentRun.query.filter_by(event_id=event.id)
        .order_by(AgentRun.created_at.desc())
        .all()
    )


def get_event_agent_run(
    event_id: str | uuid.UUID,
    run_id: str | uuid.UUID,
    user_id: uuid.UUID,
) -> AgentRun:
    """Fetch a single agent run owned by user_id for event_id, or raise 404-mapped errors."""
    event = get_user_event(str(event_id), user_id)
    parsed_run_id = _parse_uuid(run_id, AgentRunNotFoundError, "Agent run was not found.")
    run = AgentRun.query.filter_by(id=parsed_run_id, event_id=event.id).first()
    if run is None:
        raise AgentRunNotFoundError("Agent run was not found.")
    return run


def list_event_plans(event_id: str | uuid.UUID, user_id: uuid.UUID) -> list[EventPlan]:
    """Return newest-first saved plan versions for an event owned by user_id."""
    event = get_user_event(str(event_id), user_id)
    return (
        EventPlan.query.filter_by(event_id=event.id)
        .order_by(EventPlan.version_number.desc())
        .all()
    )


def get_latest_event_plan(event_id: str | uuid.UUID, user_id: uuid.UUID) -> EventPlan | None:
    """Return the latest (current) plan version for an event owned by user_id, if any."""
    event = get_user_event(str(event_id), user_id)
    plan = EventPlan.query.filter_by(event_id=event.id, is_current=True).first()
    if plan is not None:
        return plan
    return (
        EventPlan.query.filter_by(event_id=event.id)
        .order_by(EventPlan.version_number.desc())
        .first()
    )


def get_event_plan(
    event_id: str | uuid.UUID,
    plan_id: str | uuid.UUID,
    user_id: uuid.UUID,
) -> EventPlan:
    """Fetch a specific versioned EventPlan belonging to an owned event."""
    event = get_user_event(str(event_id), user_id)
    parsed_plan_id = _parse_uuid(plan_id, EventPlanNotFoundError, "Event plan was not found.")
    plan = EventPlan.query.filter_by(id=parsed_plan_id, event_id=event.id).first()
    if plan is None:
        raise EventPlanNotFoundError("Event plan was not found.")
    return plan
