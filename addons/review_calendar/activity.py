"""Collection adapter for Review Calendar."""

from __future__ import annotations

from typing import Any

from .logic import (
    CalendarReport,
    bucket_reviews,
    build_report,
    merge_forecast,
    today_iso_for_cutoff,
    window_offsets,
)


def _rollover_hour(col: Any) -> int:
    try:
        return int(col.conf.get("rollover", 4))
    except Exception:
        return 4


def _day_cutoff(col: Any) -> int:
    return int(col.sched.day_cutoff)


def _history_ms(
    col: Any,
    *,
    day_cutoff: int,
    history_days: int,
    exclude_reschedules: bool,
    current_deck_only: bool,
) -> list[int]:
    start_ms = (day_cutoff - history_days * 86400) * 1000
    clauses = [f"id >= {int(start_ms)}"]
    if exclude_reschedules:
        # Review Heatmap uses ease >= 1; same filter excludes FSRS reschedules.
        clauses.append("ease >= 1")
    if current_deck_only:
        try:
            dids = col.decks.deck_and_child_ids(col.decks.get_current_id())
        except AttributeError:
            dids = col.decks.deck_and_child_ids(col.decks.selected())
        id_list = ",".join(str(int(did)) for did in dids) or "0"
        clauses.append(
            f"cid IN (SELECT id FROM cards WHERE did IN ({id_list})"
            f" OR odid IN ({id_list}))"
        )
    where = " AND ".join(clauses)
    rows = col.db.all(f"SELECT id FROM revlog WHERE {where}")
    return [int(row[0]) for row in rows]


def _forecast_counts(
    col: Any,
    *,
    forecast_days: int,
    current_deck_only: bool,
) -> dict[int, int]:
    if forecast_days <= 0:
        return {}
    today = int(col.sched.today)
    stop = today + forecast_days
    if current_deck_only:
        try:
            dids = col.decks.deck_and_child_ids(col.decks.get_current_id())
        except AttributeError:
            dids = col.decks.deck_and_child_ids(col.decks.selected())
        id_list = ",".join(str(int(did)) for did in dids) or "0"
        deck_clause = f"did IN ({id_list})"
    else:
        deck_clause = "1"
        # Review Heatmap: review queue and day-learn only. Learning-step
        # cards (queue 1) store due as a timestamp and would land on the
        # wrong calendar day.
    rows = col.db.all(
        f"""
        SELECT due, COUNT(*)
        FROM cards
        WHERE {deck_clause}
          AND queue IN (2, 3)
          AND due >= ?
          AND due <= ?
        GROUP BY due
        """,
        today,
        stop,
    )
    forecast: dict[int, int] = {}
    for due, count in rows:
        offset = int(due) - today
        if 0 <= offset <= forecast_days:
            forecast[offset] = int(count)
    return forecast


def build_calendar(
    col: Any,
    *,
    history_days: int = 365,
    forecast_days: int = 30,
    week_start: int = 0,
    exclude_reschedules: bool = True,
    current_deck_only: bool = False,
    range_mode: str = "rolling",
    extend_to_offset: int | None = None,
) -> CalendarReport:
    history_days = max(1, min(3660, int(history_days)))
    forecast_days = max(0, min(730, int(forecast_days)))
    day_cutoff = _day_cutoff(col)
    today_iso = today_iso_for_cutoff(day_cutoff)
    start_offset, stop_offset = window_offsets(
        today_iso,
        range_mode=range_mode,
        history_days=history_days,
        forecast_days=forecast_days,
        extend_to_offset=extend_to_offset,
    )
    past_days = max(1, -start_offset + 1)
    future_days = max(0, stop_offset)
    stamps = _history_ms(
        col,
        day_cutoff=day_cutoff,
        history_days=past_days,
        exclude_reschedules=exclude_reschedules,
        current_deck_only=current_deck_only,
    )
    history = bucket_reviews(
        stamps,
        day_cutoff,
        history_days=past_days,
    )
    forecast = _forecast_counts(
        col,
        forecast_days=future_days,
        current_deck_only=current_deck_only,
    )
    counts = merge_forecast(history, forecast)
    return build_report(
        counts,
        day_cutoff,
        history_days=history_days,
        forecast_days=forecast_days,
        week_start=week_start,
        rollover_hour=_rollover_hour(col),
        range_mode=range_mode,
        extend_to_offset=extend_to_offset,
    )


def report_to_state(
    report: CalendarReport,
    *,
    simulate_target: str | None = None,
    simulate_targets: list[str] | None = None,
) -> dict[str, Any]:
    state = {
        "status": "ready",
        "today": report.today_iso,
        "today_offset": report.today_offset,
        "max_count": report.max_count,
        "week_start": report.week_start,
        "rollover_hour": report.rollover_hour,
        "days": [
            {
                "offset": day.offset,
                "count": day.count,
                "date": day.iso_date,
                "kind": day.kind,
            }
            for day in report.days
        ],
        "stats": {
            "streak_current": report.stats.streak_current,
            "streak_longest": report.stats.streak_longest,
            "percent_active": report.stats.percent_active,
            "daily_average": report.stats.daily_average,
            "days_learned": report.stats.days_learned,
        },
    }
    targets = list(simulate_targets or [])
    if simulate_target and simulate_target not in targets:
        targets.insert(0, simulate_target)
    if targets:
        state["simulate_targets"] = targets
        state["simulate_target"] = targets[0]
    return state

