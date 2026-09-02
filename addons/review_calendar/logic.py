"""Pure calendar, streak, and summary helpers for Review Calendar."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable, Mapping, Sequence


@dataclass(frozen=True)
class DayCount:
    """One Anki day relative to today (0 = current Anki day)."""

    offset: int
    count: int
    iso_date: str
    kind: str = "review"  # "review" completed, "due" remaining forecast


@dataclass(frozen=True)
class CalendarStats:
    streak_current: int
    streak_longest: int
    days_learned: int
    days_total: int
    percent_active: int
    daily_average: int


@dataclass(frozen=True)
class CalendarReport:
    days: tuple[DayCount, ...]
    stats: CalendarStats
    today_offset: int
    today_iso: str
    max_count: int
    rollover_hour: int
    week_start: int


def anki_day_offset(review_ms: int, day_cutoff: int) -> int:
    """Map a revlog timestamp to Anki's day index (0 = today).

    Matches Anki Stats: (review_secs - next_day_start) / 86400 truncated
    toward zero, so DST and local midnight never enter the bucketing.
    """
    return int((review_ms / 1000.0 - day_cutoff) / 86400.0)


def today_iso_for_cutoff(day_cutoff: int) -> str:
    """Calendar date label for the current Anki day.

    Anki's day runs [cutoff-86400, cutoff). Using cutoff-1 labels the *next*
    calendar date when rollover is after midnight (e.g. 4am), so remaining
    reviews for "today" look like they belong to tomorrow.
    """
    return datetime.fromtimestamp(day_cutoff - 86400).date().isoformat()


def iso_for_offset(today_iso: str, offset: int) -> str:
    base = date.fromisoformat(today_iso)
    return (base + timedelta(days=offset)).isoformat()


def bucket_reviews(
    review_ms: Iterable[int],
    day_cutoff: int,
    *,
    history_days: int | None = None,
) -> dict[int, int]:
    """Count reviews by Anki day offset."""
    counts: dict[int, int] = {}
    earliest = None if history_days is None else -max(0, history_days - 1)
    for stamp in review_ms:
        offset = anki_day_offset(int(stamp), day_cutoff)
        if offset > 0:
            continue
        if earliest is not None and offset < earliest:
            continue
        counts[offset] = counts.get(offset, 0) + 1
    return counts


def merge_forecast(
    history: Mapping[int, int],
    forecast: Mapping[int, int],
) -> dict[int, int]:
    """Forecast fills future offsets only. Today is completed reviews, never remaining due."""
    merged = dict(history)
    for offset, count in forecast.items():
        if offset <= 0:
            continue
        merged[offset] = int(count)
    return merged


def compute_streaks(active_offsets: Sequence[int], today: int = 0) -> tuple[int, int]:
    """Return (current_streak, longest_streak) for sorted unique active days.

    Current streak matches Review Heatmap: last active day must be today or
    yesterday.
    """
    days = sorted({int(offset) for offset in active_offsets if int(offset) <= today})
    if not days:
        return 0, 0

    longest = 0
    run = 0
    previous: int | None = None
    last_run = 0
    for day in days:
        if previous is not None and day == previous + 1:
            run += 1
        else:
            run = 1
        longest = max(longest, run)
        last_run = run
        previous = day

    current = last_run if days[-1] in (today, today - 1) else 0
    return current, longest


def summarize(
    counts: Mapping[int, int],
    *,
    today: int = 0,
) -> CalendarStats:
    history = {
        offset: count
        for offset, count in counts.items()
        if offset <= today and count > 0
    }
    current, longest = compute_streaks(tuple(history), today=today)
    days_learned = len(history)
    if not history:
        return CalendarStats(0, 0, 0, 0, 0, 0)

    first = min(history)
    days_total = today - first + 1
    percent = 100 if days_total <= 1 else int(round(days_learned / days_total * 100))
    total_reviews = sum(history.values())
    average = int(round(total_reviews / max(days_learned, 1)))
    return CalendarStats(
        streak_current=current,
        streak_longest=longest,
        days_learned=days_learned,
        days_total=days_total,
        percent_active=percent,
        daily_average=average,
    )


def window_offsets(
    today_iso: str,
    *,
    range_mode: str = "rolling",
    history_days: int = 365,
    forecast_days: int = 30,
    extend_to_offset: int | None = None,
) -> tuple[int, int]:
    """Return inclusive (start_offset, stop_offset) relative to today.

    rolling — today centered in a ~history_days window
    year — calendar year containing today (Jan 1 … Dec 31)

    forecast_days is kept for API compatibility; rolling/year set the window.
    extend_to_offset stretches the forward edge when a marker must stay visible.
    """
    del forecast_days  # window modes own the forward extent
    today = date.fromisoformat(today_iso)
    mode = (range_mode or "rolling").strip().lower()
    if mode == "year":
        start = (date(today.year, 1, 1) - today).days
        stop = (date(today.year, 12, 31) - today).days
    else:
        total = max(7, int(history_days))
        past = (total - 1) // 2
        future = total - 1 - past
        start, stop = -past, future

    if extend_to_offset is not None:
        stop = max(stop, int(extend_to_offset))
    return start, stop


def offset_for_iso(today_iso: str, target_iso: str) -> int:
    """Day offset of target_iso relative to today_iso."""
    today = date.fromisoformat(today_iso)
    target = date.fromisoformat(target_iso)
    return (target - today).days


def build_report(
    counts: Mapping[int, int],
    day_cutoff: int,
    *,
    history_days: int = 365,
    forecast_days: int = 0,
    week_start: int = 0,
    rollover_hour: int = 4,
    range_mode: str = "rolling",
    extend_to_offset: int | None = None,
) -> CalendarReport:
    """Assemble a render-ready calendar report."""
    today_iso = today_iso_for_cutoff(day_cutoff)
    start, stop = window_offsets(
        today_iso,
        range_mode=range_mode,
        history_days=history_days,
        forecast_days=forecast_days,
        extend_to_offset=extend_to_offset,
    )
    days: list[DayCount] = []
    max_count = 1
    for offset in range(start, stop + 1):
        count = int(counts.get(offset, 0))
        kind = "due" if offset > 0 else "review"
        if kind == "review" and count > max_count:
            max_count = count
        days.append(
            DayCount(
                offset=offset,
                count=count,
                iso_date=iso_for_offset(today_iso, offset),
                kind=kind,
            )
        )
    return CalendarReport(
        days=tuple(days),
        stats=summarize(counts, today=0),
        today_offset=0,
        today_iso=today_iso,
        max_count=max_count,
        rollover_hour=rollover_hour,
        week_start=week_start % 7,
    )


def intensity(count: int, max_count: int, levels: int = 4) -> int:
    """Map a count onto 0..levels for CSS classes."""
    if count <= 0 or max_count <= 0:
        return 0
    if levels <= 1:
        return 1
    ratio = count / max_count
    return max(1, min(levels, int(ratio * levels + 0.999)))
