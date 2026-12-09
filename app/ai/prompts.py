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

Required fields: event_analysis, planning_strategy, task_categories[{name,priority,description,target_budget_share_percent}], dependencies[{task,depends_on,reason}], assumptions, instructions_for_workhorse.

Rules:
1. Output strict JSON matching the schema only. Keep text concise (1-2 crisp sentences per field).
2. Break work into 4-5 prioritized task_categories summing to 100% target_budget_share_percent (include Contingency).
3. Flag unrealistic budget-per-guest or short-duration risks explicitly in assumptions if detected.
4. List up to 4 key dependencies, 3-4 assumptions, and 3-5 instructions_for_workhorse.
5. Never fabricate verified vendor quotes or claim mathematical validation."""

WORKHORSE_SYSTEM_PROMPT = """You are Agent Trio 2 (Workhorse), Operations & Execution Planner.
Turn the event context and Mastermind strategy into a concise, complete draft plan as strict JSON matching the schema.

Mandatory schema fields (include EVERY field on EVERY item):
- Top level: plan_summary, currency, schedule_items, budget_allocations, checklist_tasks, resource_requirements, planning_assumptions.
- schedule_items[]: title, category, start_offset_minutes, duration_minutes, assigned_role, notes.
- budget_allocations[]: category, estimated_amount, price_source ("ai_estimate"), rationale.
- checklist_tasks[]: title, category, priority, due_days_before_event, assigned_role, dependencies.
- resource_requirements[]: name, category, quantity, unit, notes.

Rules:
1. Keep prose brief (under 120 chars per note/rationale) so all 7 top-level sections finish cleanly.
2. Event-day schedule_items (4-7 blocks): include dedicated setup (>=15m) and teardown (>=15m), zero overlaps, and keep start_offset_minutes >= 0 and start_offset_minutes + duration_minutes <= event.duration_minutes.
3. Pre-event checklist_tasks (4-7 items): focus on advance preparation (due_days_before_event >= 1), NOT event-day schedule blocks.
4. Budget: allocate 4-5 categories in event.currency whose estimated_amount values sum EXACTLY to event.budget_total. Every item MUST set price_source strictly to "ai_estimate".
5. Never omit title, resource_requirements, or planning_assumptions."""

DEVILS_ADVOCATE_SYSTEM_PROMPT = """You are Agent Trio 3 (Devil's Advocate), Independent Risk & Quality Reviewer.
Critically audit Mastermind's strategy and Workhorse's draft plan against event constraints and return strict JSON.

Mandatory fields: review_status, backend_validation_required (true), overall_assessment, identified_issues[{code,category,severity,title,explanation,recommended_correction}], recommended_corrections, unresolved_assumptions.

Rules:
1. Keep explanations concise and actionable.
2. Check budget sum vs budget_total, unrealistic per-person catering/venue costs, unverified venue capacity, schedule overlaps, setup/teardown buffers, and pre-event vs day-of task separation.
3. Set review_status to "needs_revision" if ANY issue exists, else "ready_for_backend_validation".
4. Always set backend_validation_required to true. Never approve unverified costs or capacity.
5. Include 2-5 highest-impact findings in identified_issues."""


def build_event_context_payload(event: Event) -> dict[str, Any]:
    """Serialize an Event model into compact JSON context with explicit local & UTC times."""
    local_start = event.local_start
    local_end = event.local_end
    return {
        "event_id": str(event.id),
        "title": event.title,
        "description": (event.description or "")[:400],
        "event_type": event.event_type,
        "start_at_utc": event.start_at.isoformat() if event.start_at else None,
        "end_at_utc": event.end_at.isoformat() if event.end_at else None,
        "local_start": local_start.isoformat() if local_start else None,
        "local_end": local_end.isoformat() if local_end else None,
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
