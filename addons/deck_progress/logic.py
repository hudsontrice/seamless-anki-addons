"""Pure helpers for Deck Progress forecasts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from math import ceil
from typing import Iterable, Sequence


@dataclass(frozen=True)
class SimulationSeries:
    reviews: tuple[int, ...]
    new: tuple[int, ...]
    seconds: tuple[float, ...]


def quote_search(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def introduced_by(
    remaining: int,
    daily_limit: int,
    start: date | None = None,
    today_capacity: int | None = None,
) -> date | None:
    """Return the inclusive date on which all remaining cards are introduced."""
    start = start or date.today()
    if remaining <= 0:
        return start
    if daily_limit <= 0:
        return None
    today_capacity = (
        daily_limit if today_capacity is None else max(0, today_capacity)
    )
    if remaining <= today_capacity:
        return start
    future_cards = remaining - today_capacity
    return start + timedelta(days=ceil(future_cards / daily_limit))


def required_daily(
    remaining: int, target: date, start: date | None = None
) -> int | None:
    """Return the daily pace needed over the inclusive date range."""
    start = start or date.today()
    available_days = (target - start).days + 1
    if available_days <= 0:
        return None
    return ceil(max(0, remaining) / available_days)


def allocate_limit(
    total_limit: int, weights: Sequence[int], caps: Sequence[int]
) -> tuple[int, ...]:
    """Allocate a shared daily limit without exceeding group caps."""
    if len(weights) != len(caps):
        raise ValueError("weights and caps must have equal lengths")
    if not weights:
        return ()

    available = max(0, int(total_limit))
    allocations = [0] * len(weights)
    active = [
        index
        for index, (weight, cap) in enumerate(zip(weights, caps))
        if weight > 0 and cap > 0
    ]
    while available and active:
        index = min(
            active,
            key=lambda item: allocations[item] / max(1, weights[item]),
        )
        allocations[index] += 1
        available -= 1
        if allocations[index] >= caps[index]:
            active.remove(index)
    return tuple(allocations)


def aggregate_series(
    series: Iterable[SimulationSeries], days: int
) -> SimulationSeries:
    reviews = [0] * days
    new = [0] * days
    seconds = [0.0] * days
    for item in series:
        for index in range(days):
            if index < len(item.reviews):
                reviews[index] += max(0, int(item.reviews[index]))
            if index < len(item.new):
                new[index] += max(0, int(item.new[index]))
            if index < len(item.seconds):
                seconds[index] += max(0.0, float(item.seconds[index]))
    return SimulationSeries(tuple(reviews), tuple(new), tuple(seconds))


def estimate_new_card_reviews(
    daily_new: Sequence[int],
    learning_steps: int,
    graduating_interval: int,
    initial_ease: float,
) -> tuple[int, ...]:
    """Estimate follow-up work for new cards when FSRS is unavailable."""
    days = len(daily_new)
    reviews = [0] * days
    graduating_interval = max(1, int(graduating_interval))
    initial_ease = max(1.3, float(initial_ease))
    same_day_repetitions = max(0, int(learning_steps) - 1)

    for introduced_on, count in enumerate(daily_new):
        count = max(0, int(count))
        if not count:
            continue
        reviews[introduced_on] += count * same_day_repetitions
        interval = graduating_interval
        due_on = introduced_on + interval
        while due_on < days:
            reviews[due_on] += count
            interval = max(interval + 1, round(interval * initial_ease))
            due_on += interval
    return tuple(reviews)


def summary(
    series: SimulationSeries,
    review_limit: int,
    start: date | None = None,
) -> dict[str, int | float | str | None]:
    start = start or date.today()
    totals = [
        reviews + new
        for reviews, new in zip(series.reviews, series.new)
    ]
    if not totals:
        return {
            "average": 0.0,
            "peak": 0,
            "peak_date": None,
            "days_over_limit": 0,
            "average_minutes": 0.0,
            "peak_minutes": 0.0,
        }
    peak = max(totals)
    peak_index = totals.index(peak)
    return {
        "average": round(sum(totals) / len(totals), 1),
        "peak": peak,
        "peak_date": (start + timedelta(days=peak_index)).isoformat(),
        "days_over_limit": sum(
            1 for value in series.reviews if value > max(0, review_limit)
        ),
        "average_minutes": round(
            sum(series.seconds) / max(1, len(series.seconds)) / 60, 1
        ),
        "peak_minutes": round(max(series.seconds, default=0.0) / 60, 1),
    }
