"""Versioned system prompts and compact structured payload builders for Agent Trio."""

from __future__ import annotations

from typing import Any

from app.models.event import Event
from app.schemas.ai import MastermindOutput, WorkhorseOutput

MASTERMIND_PROMPT_VERSION = "mastermind_v1"
WORKHORSE_PROMPT_VERSION = "workhorse_v1"
DEVILS_ADVOCATE_PROMPT_VERSION = "devils_advocate_v1"

MASTERMIND_SYSTEM_PROMPT = """You are Agent Trio 1 (Mastermind), Senior Event Strategy Architect.
Analyze the event details and return concise, realistic planning strategy as strict JSON matching the schema.

Rules:
1. Output strict JSON matching the schema only. Keep text concise (1-2 clear sentences per field).
2. Break work into 4-6 prioritized task_categories summing near 100% target_budget_share_percent (include Contingency).
3. List up to 5 critical dependencies, 3-5 explicit assumptions, and 3-5 instructions_for_workhorse.
4. Never fabricate verified vendor quotes or claim final mathematical validation."""

WORKHORSE_SYSTEM_PROMPT = """You are Agent Trio 2 (Workhorse), Operations & Execution Planner.
Turn the event context and Mastermind strategy into a compact, practical draft plan as strict JSON matching the schema.

Rules:
1. Output strict JSON matching the schema only. Keep rationales and notes crisp (under 140 chars each).
2. Generate 5-8 chronological schedule_items using start_offset_minutes from 0 and realistic duration_minutes.
3. Generate 4-6 budget_allocations in the event currency.
4. CRITICAL PRICE RULE: NEVER fabricate verified vendor quotes; every budget item MUST set price_source strictly to "ai_estimate".
5. Include 5-8 actionable checklist_tasks, 4-6 resource_requirements, and 2-4 planning_assumptions."""

DEVILS_ADVOCATE_SYSTEM_PROMPT = """You are Agent Trio 3 (Devil's Advocate), Independent Risk & Quality Reviewer.
Critically audit Mastermind's strategy and Workhorse's draft plan against event constraints and return strict JSON.

Rules:
1. Output strict JSON matching the schema only. Keep explanations concise and actionable.
2. Check budget totals vs cap, contingency buffer, schedule overlaps, setup/teardown gaps, guest capacity, and missing tasks.
3. Set review_status strictly to "needs_revision" if any critical/high/medium issue exists, else "ready_for_backend_validation".
4. CRITICAL VERIFICATION RULE: Always set backend_validation_required to true. Never claim mathematical verification without backend checks.
5. Limit identified_issues to the 2-5 highest-impact findings."""


def build_event_context_payload(event: Event) -> dict[str, Any]:
    """Serialize an Event model into compact JSON context without user PII."""
    return {
        "event_id": str(event.id),
        "title": event.title,
        "description": (event.description or "")[:400],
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
        "task": "Analyze event requirements and produce structured strategy for Workhorse.",
        "event": build_event_context_payload(event),
    }


def build_workhorse_payload(event: Event, mastermind_output: MastermindOutput) -> dict[str, Any]:
    """Build compact structured input payload for Agent Trio 2 (Workhorse)."""
    compact_strategy = {
        "planning_strategy": mastermind_output.planning_strategy,
        "task_categories": [
            {
                "name": cat.name,
                "priority": cat.priority,
                "target_budget_share_percent": cat.target_budget_share_percent,
            }
            for cat in mastermind_output.task_categories
        ],
        "dependencies": [
            {"task": dep.task, "depends_on": dep.depends_on}
            for dep in mastermind_output.dependencies
        ],
        "assumptions": mastermind_output.assumptions,
        "instructions_for_workhorse": mastermind_output.instructions_for_workhorse,
    }
    return {
        "task": "Generate schedule, ai_estimate budget allocations, checklist, and resources from Mastermind strategy.",
        "event": build_event_context_payload(event),
        "mastermind_strategy": compact_strategy,
    }


def build_devils_advocate_payload(
    event: Event,
    mastermind_output: MastermindOutput,
    workhorse_output: WorkhorseOutput,
) -> dict[str, Any]:
    """Build compact structured input payload for Agent Trio 3 (Devil's Advocate)."""
    compact_strategy = {
        "planning_strategy": mastermind_output.planning_strategy,
        "task_categories": [
            {
                "name": cat.name,
                "priority": cat.priority,
                "target_budget_share_percent": cat.target_budget_share_percent,
            }
            for cat in mastermind_output.task_categories
        ],
        "assumptions": mastermind_output.assumptions,
    }
    compact_workhorse = {
        "currency": workhorse_output.currency,
        "estimated_total_sum": str(workhorse_output.compute_total_estimated_cost()),
        "schedule_items": [
            {
                "title": s.title,
                "category": s.category,
                "start_offset_minutes": s.start_offset_minutes,
                "duration_minutes": s.duration_minutes,
            }
            for s in workhorse_output.schedule_items
        ],
        "budget_allocations": [
            {
                "category": b.category,
                "estimated_amount": b.estimated_amount,
                "price_source": b.price_source,
            }
            for b in workhorse_output.budget_allocations
        ],
        "checklist_tasks": [
            {
                "title": t.title,
                "priority": t.priority,
                "due_days_before_event": t.due_days_before_event,
                "dependencies": t.dependencies,
            }
            for t in workhorse_output.checklist_tasks
        ],
        "resource_requirements": [
            {"name": r.name, "quantity": r.quantity, "unit": r.unit}
            for r in workhorse_output.resource_requirements
        ],
        "planning_assumptions": workhorse_output.planning_assumptions,
    }
    return {
        "task": "Audit Mastermind strategy and Workhorse draft plan for risks, budget/schedule/capacity gaps, and unverified assumptions.",
        "event": build_event_context_payload(event),
        "mastermind_strategy": compact_strategy,
        "workhorse_plan": compact_workhorse,
    }
