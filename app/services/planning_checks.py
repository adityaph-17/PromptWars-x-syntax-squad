"""Deterministic backend planning checks and Devil's Advocate preservation rules."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.models.event import Event
from app.schemas.ai import DevilsAdvocateOutput, WorkhorseOutput

_MIN_SETUP_MINUTES = 15
_MIN_TEARDOWN_MINUTES = 15

_MIN_PER_PERSON_CATERING: dict[str, Decimal] = {
    "USD": Decimal("12.00"),
    "EUR": Decimal("12.00"),
    "GBP": Decimal("10.00"),
    "CAD": Decimal("15.00"),
    "AUD": Decimal("16.00"),
    "INR": Decimal("150.00"),
}

_SETUP_KEYWORDS = ("setup", "load-in", "load in", "soundcheck", "staging", "prep")
_TEARDOWN_KEYWORDS = ("teardown", "tear down", "cleanup", "clean up", "strike", "load-out", "debrief")
_CATERING_KEYWORDS = ("cater", "food", "meal", "lunch", "dinner", "breakfast", "refreshment", "beverage", "tea", "snack")
_PRE_EVENT_TASK_KEYWORDS = ("venue", "contract", "permit", "cater", "vendor", "quote", "book", "deposit")


def _issue(
    *,
    code: str,
    category: str,
    severity: str,
    title: str,
    explanation: str,
    recommended_correction: str,
) -> dict[str, Any]:
    return {
        "code": code,
        "category": category,
        "severity": severity,
        "title": title,
        "explanation": explanation,
        "recommended_correction": recommended_correction,
        "source": "backend_audit",
    }


def verify_event_timing_and_timezone(event: Event) -> list[dict[str, Any]]:
    """Validate event timezone conversion and start/end window consistency."""
    issues: list[dict[str, Any]] = []
    if event.start_at is None or event.end_at is None or event.end_at <= event.start_at:
        issues.append(
            _issue(
                code="INVALID_EVENT_TIME_WINDOW",
                category="schedule",
                severity="critical",
                title="Invalid event start or end timestamp",
                explanation="Event end timestamp must strictly follow the start timestamp.",
                recommended_correction="Update event start and end times before generating or approving a plan.",
            )
        )
        return issues

    try:
        tz = ZoneInfo(event.timezone)
        local_start = event.start_at.astimezone(tz)
        local_end = event.end_at.astimezone(tz)
        if local_end <= local_start:
            raise ValueError("Converted local end does not follow local start.")
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        issues.append(
            _issue(
                code="INVALID_EVENT_TIMEZONE",
                category="schedule",
                severity="critical",
                title="Invalid event timezone configuration",
                explanation=f"Timezone '{event.timezone}' could not convert event timestamps reliably.",
                recommended_correction="Select a valid IANA timezone such as UTC or Asia/Kolkata.",
            )
        )
    return issues


def evaluate_plan_consistency(
    event: Event,
    workhorse: WorkhorseOutput,
) -> list[dict[str, Any]]:
    """Audit Workhorse draft plan against event budget, capacity, timing, and separation rules."""
    issues = verify_event_timing_and_timezone(event)

    # 1. Currency and Decimal budget equality checks
    if workhorse.currency != event.currency:
        issues.append(
            _issue(
                code="CURRENCY_MISMATCH",
                category="budget",
                severity="critical",
                title="Plan currency does not match event currency",
                explanation=(
                    f"Workhorse produced allocations in {workhorse.currency}, "
                    f"but the event budget is denominated in {event.currency}."
                ),
                recommended_correction=f"Regenerate or convert all allocations to {event.currency}.",
            )
        )

    event_budget = Decimal(str(event.budget_total)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    allocated_total = workhorse.compute_total_estimated_cost()
    diff = (allocated_total - event_budget).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if abs(diff) > Decimal("0.01"):
        direction = "exceeds" if diff > 0 else "falls below"
        issues.append(
            _issue(
                code="BUDGET_ALLOCATION_MISMATCH",
                category="budget",
                severity="critical" if diff > 0 else "high",
                title="Allocated budget does not equal total event budget",
                explanation=(
                    f"AI-estimated allocations total {event.currency} {allocated_total}, which {direction} "
                    f"the event budget of {event.currency} {event_budget} by {event.currency} {abs(diff)}."
                ),
                recommended_correction=f"Adjust category allocations so they sum exactly to {event.currency} {event_budget}.",
            )
        )

    # 2. Unrealistic per-person catering / total budget checks (Decimal math)
    guests = max(1, int(event.guest_count))
    catering_total = sum(
        (
            Decimal(str(item.estimated_amount))
            for item in workhorse.budget_allocations
            if any(kw in item.category.lower() or kw in item.rationale.lower() for kw in _CATERING_KEYWORDS)
        ),
        Decimal("0.00"),
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    min_catering_pp = _MIN_PER_PERSON_CATERING.get(event.currency, Decimal("10.00"))
    if catering_total > Decimal("0.00"):
        catering_pp = (catering_total / Decimal(guests)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if catering_pp < min_catering_pp:
            severity = "critical" if catering_pp < (min_catering_pp / Decimal("2")) else "high"
            issues.append(
                _issue(
                    code="UNREALISTIC_PER_PERSON_CATERING",
                    category="budget",
                    severity=severity,
                    title="Per-person catering budget appears unrealistic",
                    explanation=(
                        f"Estimated catering of {event.currency} {catering_total} for {guests} guests is "
                        f"{event.currency} {catering_pp} per person, below the baseline threshold of "
                        f"{event.currency} {min_catering_pp} per guest."
                    ),
                    recommended_correction="Verify actual catering vendor quotes per attendee or reduce guest count/menu scope.",
                )
            )
    elif (event_budget / Decimal(guests)) < min_catering_pp and event.duration_minutes >= 90:
        issues.append(
            _issue(
                code="LOW_TOTAL_BUDGET_PER_GUEST",
                category="budget",
                severity="high",
                title="Total budget per guest may be insufficient",
                explanation=(
                    f"Total budget is {(event_budget / Decimal(guests)).quantize(Decimal('0.01'))} {event.currency} "
                    f"per guest for {guests} attendees without a viable hospitality allocation."
                ),
                recommended_correction="Confirm vendor pricing or adjust scope before approving the plan.",
            )
        )

    # 3. Explicitly retain unverified cost & venue capacity gates
    if any(item.price_source == "ai_estimate" for item in workhorse.budget_allocations):
        issues.append(
            _issue(
                code="UNVERIFIED_MARKET_PRICES",
                category="budget",
                severity="medium",
                title="Budget relies on unverified AI cost estimates",
                explanation="All line items use AI estimates rather than verified vendor quotations.",
                recommended_correction="Replace AI estimates with signed vendor quotes before final approval.",
            )
        )

    issues.append(
        _issue(
            code="UNVERIFIED_VENUE_CAPACITY",
            category="capacity",
            severity="high",
            title="Venue capacity is unverified against guest count",
            explanation=(
                f"Expected attendance is {guests} guests at '{event.location}', "
                "but no confirmed venue capacity certificate or floor plan is attached."
            ),
            recommended_correction=f"Verify in writing that '{event.location}' safely accommodates at least {guests} guests.",
        )
    )

    # 4. Schedule bounds, overlaps, setup & teardown checks
    event_duration = max(1, int(event.duration_minutes))
    sorted_blocks = sorted(
        workhorse.schedule_items,
        key=lambda b: (b.start_offset_minutes, b.start_offset_minutes + b.duration_minutes),
    )

    out_of_bounds = [
        b for b in sorted_blocks if b.start_offset_minutes + b.duration_minutes > event_duration
    ]
    if out_of_bounds:
        bad_names = ", ".join(b.title for b in out_of_bounds[:3])
        issues.append(
            _issue(
                code="SCHEDULE_EXCEEDS_EVENT_WINDOW",
                category="schedule",
                severity="critical",
                title="Schedule blocks exceed the configured event duration",
                explanation=(
                    f"Schedule block(s) ({bad_names}) end past the {event_duration}-minute event window."
                ),
                recommended_correction="Shorten activities or widen event start/end hours so all blocks finish inside event duration.",
            )
        )

    overlaps: list[str] = []
    for prev, curr in zip(sorted_blocks, sorted_blocks[1:]):
        prev_end = prev.start_offset_minutes + prev.duration_minutes
        if curr.start_offset_minutes < prev_end:
            overlaps.append(f"'{prev.title}' overlaps '{curr.title}'")
    if overlaps:
        issues.append(
            _issue(
                code="SCHEDULE_OVERLAP",
                category="schedule",
                severity="critical",
                title="Schedule contains overlapping time blocks",
                explanation="; ".join(overlaps[:3]) + ".",
                recommended_correction="Adjust start offsets or durations so schedule items do not collide.",
            )
        )

    setup_minutes = sum(
        b.duration_minutes
        for b in sorted_blocks
        if any(kw in b.category.lower() or kw in b.title.lower() for kw in _SETUP_KEYWORDS)
    )
    if setup_minutes < _MIN_SETUP_MINUTES:
        issues.append(
            _issue(
                code="INSUFFICIENT_SETUP_DURATION",
                category="schedule",
                severity="high",
                title="Dedicated setup duration is missing or too short",
                explanation=f"Scheduled setup time is {setup_minutes}m (minimum recommended is {_MIN_SETUP_MINUTES}m).",
                recommended_correction=f"Include at least {_MIN_SETUP_MINUTES} minutes of load-in and AV setup before sessions begin.",
            )
        )

    teardown_minutes = sum(
        b.duration_minutes
        for b in sorted_blocks
        if any(kw in b.category.lower() or kw in b.title.lower() for kw in _TEARDOWN_KEYWORDS)
    )
    if teardown_minutes < _MIN_TEARDOWN_MINUTES:
        issues.append(
            _issue(
                code="INSUFFICIENT_TEARDOWN_DURATION",
                category="schedule",
                severity="high",
                title="Dedicated teardown duration is missing or too short",
                explanation=f"Scheduled teardown/strike time is {teardown_minutes}m (minimum recommended is {_MIN_TEARDOWN_MINUTES}m).",
                recommended_correction=f"Include at least {_MIN_TEARDOWN_MINUTES} minutes of teardown and venue close-out.",
            )
        )

    # 5. Distinguish pre-event preparation tasks from event-day schedule items
    zero_day_prep = [
        task.title
        for task in workhorse.checklist_tasks
        if task.due_days_before_event == 0
        and any(kw in task.title.lower() or kw in task.category.lower() for kw in _PRE_EVENT_TASK_KEYWORDS)
    ]
    if zero_day_prep:
        issues.append(
            _issue(
                code="PRE_EVENT_TASK_DUE_DAY_ZERO",
                category="dependencies",
                severity="medium",
                title="Pre-event booking or contract task scheduled on event day",
                explanation=(
                    f"Preparation task(s) ({', '.join(zero_day_prep[:3])}) have due_days_before_event=0 instead of advance lead time."
                ),
                recommended_correction="Assign advance preparation lead times (>= 1 day before event) to pre-event logistics.",
            )
        )

    return issues


def merge_review_issues(
    devils_advocate: DevilsAdvocateOutput,
    backend_issues: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Preserve every Devil's Advocate issue untouched and append backend audit findings."""
    merged: list[dict[str, Any]] = []
    seen_codes: set[str] = set()
    for item in devils_advocate.identified_issues:
        dumped = item.model_dump(mode="json")
        dumped.setdefault("source", "devils_advocate")
        merged.append(dumped)
        seen_codes.add(str(item.code).upper())

    for issue in backend_issues:
        code = str(issue.get("code") or "").upper()
        if code not in seen_codes:
            merged.append(issue)
            seen_codes.add(code)
    return merged


def is_plan_approvable(
    *,
    ai_verified: bool,
    review_issues: list[dict[str, Any]],
    has_verified_evidence: bool = False,
) -> tuple[bool, str | None]:
    """Never permit approval while unverified, critical issues exist, or evidence is missing."""
    if not ai_verified:
        return False, "Plan has not passed deterministic backend verification (Phase 4)."
    critical_issues = [
        issue for issue in review_issues if str(issue.get("severity") or "").lower() == "critical"
    ]
    if critical_issues:
        return False, f"Blocked by {len(critical_issues)} critical review issue(s)."
    if not has_verified_evidence:
        unverified = [
            issue
            for issue in review_issues
            if str(issue.get("code") or "") in ("UNVERIFIED_MARKET_PRICES", "UNVERIFIED_VENUE_CAPACITY")
        ]
        if unverified:
            return False, "Venue capacity and estimated costs remain unverified."
    return True, None
