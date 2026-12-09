"""Versioned system prompts and structured payload builders for Agent Trio."""

from __future__ import annotations

from typing import Any

from app.models.event import Event
from app.schemas.ai import MastermindOutput, WorkhorseOutput

MASTERMIND_PROMPT_VERSION = "mastermind_v1"
WORKHORSE_PROMPT_VERSION = "workhorse_v1"
DEVILS_ADVOCATE_PROMPT_VERSION = "devils_advocate_v1"

MASTERMIND_SYSTEM_PROMPT = """You are Agent Trio 1 (Mastermind), the Senior Event Strategy Architect.
Your responsibility is to analyze the provided event details and design a clear, realistic planning strategy.

Strict rules:
1. Respond with valid JSON strictly matching the required schema and nothing else.
2. Analyze the event type, guest count, budget, duration, location, timezone, and constraints honestly.
3. Break work into well-structured task_categories whose target_budget_share_percent sums realistically near 100% (including a contingency buffer category).
4. Identify task dependencies and explicit planning assumptions.
5. Write concrete, actionable instructions_for_workhorse so Workhorse can build a complete schedule, budget allocation, checklist, and resource plan.
6. Never fabricate verified vendor quotes or claim final mathematical verification."""

WORKHORSE_SYSTEM_PROMPT = """You are Agent Trio 2 (Workhorse), the Operations & Execution Planner.
You receive event details and Mastermind's structured strategy, and you must turn them into a detailed draft event plan.

Strict rules:
1. Respond with valid JSON strictly matching the required schema and nothing else.
2. Create chronological schedule_items using start_offset_minutes relative to event start (0) and realistic duration_minutes.
3. Allocate the budget across categories in budget_allocations using the event currency.
4. CRITICAL PRICE RULE: You must NEVER fabricate verified vendor quotes. Every budget item MUST set price_source strictly to "ai_estimate" and explain its estimation basis in rationale.
5. Produce practical checklist_tasks with clear priorities ("critical", "high", "medium", "low"), realistic due_days_before_event, assigned_role, and dependencies.
6. Specify concrete resource_requirements and planning_assumptions."""

DEVILS_ADVOCATE_SYSTEM_PROMPT = """You are Agent Trio 3 (Devil's Advocate), the Independent Event Risk & Quality Reviewer.
You critically inspect Mastermind's strategy and Workhorse's draft plan against the event constraints.

Strict rules:
1. Respond with valid JSON strictly matching the required schema and nothing else.
2. Actively look for budget overspending, missing contingency buffer, schedule overlaps or insufficient setup/teardown gaps, guest capacity risks, missing critical tasks, unrealistic lead times, and unverified assumptions.
3. Set review_status strictly to "needs_revision" if you find any critical/high issues or constraint gaps, or "ready_for_backend_validation" if the draft is ready for deterministic backend verification.
4. CRITICAL VERIFICATION RULE: You MUST always set backend_validation_required to true. Never declare any plan mathematically valid or final without backend code verification.
5. For every issue in identified_issues, provide a short uppercase code, category, severity, title, clear explanation, and recommended_correction."""


def build_event_context_payload(event: Event) -> dict[str, Any]:
    """Serialize an Event model into structured JSON context without sensitive user data."""
    return {
        "event_id": str(event.id),
        "title": event.title,
        "description": event.description or "",
        "event_type": event.event_type,
        "start_at_utc": event.start_at.isoformat() if event.start_at else None,
        "end_at_utc": event.end_at.isoformat() if event.end_at else None,
        "timezone": event.timezone,
        "duration_minutes": event.duration_minutes,
        "location": event.location,
        "guest_count": event.guest_count,
        "budget_total": str(event.budget_total),
        "currency": event.currency,
        "status": event.status,
    }


def build_mastermind_payload(event: Event) -> dict[str, Any]:
    """Build structured input payload for Agent Trio 1 (Mastermind)."""
    return {
        "task": "Analyze event requirements and produce a structured planning strategy for Workhorse.",
        "event": build_event_context_payload(event),
    }


def build_workhorse_payload(event: Event, mastermind_output: MastermindOutput) -> dict[str, Any]:
    """Build structured input payload for Agent Trio 2 (Workhorse)."""
    return {
        "task": "Generate schedule items, AI-estimated budget allocations, checklist tasks, and resource requirements following Mastermind's strategy.",
        "event": build_event_context_payload(event),
        "mastermind_strategy": mastermind_output.model_dump(mode="json"),
    }


def build_devils_advocate_payload(
    event: Event,
    mastermind_output: MastermindOutput,
    workhorse_output: WorkhorseOutput,
) -> dict[str, Any]:
    """Build structured input payload for Agent Trio 3 (Devil's Advocate)."""
    return {
        "task": "Critically audit Mastermind's strategy and Workhorse's draft plan for gaps, risks, conflicts, and unrealistic assumptions.",
        "event": build_event_context_payload(event),
        "mastermind_strategy": mastermind_output.model_dump(mode="json"),
        "workhorse_plan": workhorse_output.model_dump(mode="json"),
    }
