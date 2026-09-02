"""Collection-facing forecast adapter for Deck Progress."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from .logic import (
    SimulationSeries,
    aggregate_series,
    allocate_limit,
    estimate_new_card_reviews,
    introduced_by,
    quote_search,
    summary,
)


@dataclass(frozen=True)
class DeckGroup:
    deck_name: str
    deck_ids: tuple[int, ...]
    search: str
    unseen: int
    active: int
    suspended_new: int
    config: Any
    state: Any


def _value(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _deck_id(deck: Any) -> int:
    return int(_value(deck, "id", 0))


def _deck_name(deck: Any) -> str:
    return str(_value(deck, "name", "") or "")


def _is_filtered(deck: Any) -> bool:
    if isinstance(deck, dict):
        return bool(deck.get("dyn"))
    return bool(getattr(deck, "is_filtered", lambda: False)())


def _has_field(message: Any, name: str) -> bool:
    try:
        return bool(message.HasField(name))
    except (AttributeError, ValueError):
        return _value(message, name) is not None


def _config_for_state(state: Any) -> Any:
    config_id = int(state.current_deck.config_id)
    for entry in state.all_config:
        if int(entry.config.id) == config_id:
            return entry.config.config
    return state.defaults.config


def _effective_limits(
    state: Any, config: Any, include_today: bool = False
) -> tuple[int, int]:
    current = state.current_deck
    new_limit = int(config.new_per_day)
    review_limit = int(config.reviews_per_day)

    if _has_field(current.limits, "new"):
        new_limit = int(current.limits.new)
    if _has_field(current.limits, "review"):
        review_limit = int(current.limits.review)

    if (
        include_today
        and bool(current.limits.new_today_active)
        and _has_field(current.limits, "new_today")
    ):
        new_limit = int(current.limits.new_today)
    if (
        include_today
        and bool(current.limits.review_today_active)
        and _has_field(current.limits, "review_today")
    ):
        review_limit = int(current.limits.review_today)
    if not bool(state.new_cards_ignore_review_limit):
        new_limit = min(new_limit, review_limit)
    return max(0, new_limit), max(0, review_limit)


def _path_limits(
    col: Any,
    selected_name: str,
    deck_name: str,
    include_today: bool = False,
    include_above_selected: bool = False,
) -> tuple[int, int]:
    by_name = {
        _deck_name(deck): deck
        for deck in col.decks.all()
        if not _is_filtered(deck)
    }
    parts = deck_name.split("::")
    selected_depth = len(selected_name.split("::"))
    limits: list[tuple[int, int]] = []
    for depth in range(1, len(parts) + 1):
        if depth < selected_depth and not include_above_selected:
            continue
        name = "::".join(parts[:depth])
        deck = by_name.get(name)
        if deck is None:
            continue
        state = col.decks.get_deck_configs_for_update(_deck_id(deck))
        config = _config_for_state(state)
        limits.append(_effective_limits(state, config, include_today))
    if not limits:
        return (0, 0)
    return (
        min(item[0] for item in limits),
        min(item[1] for item in limits),
    )


def _ids_sql(deck_ids: tuple[int, ...]) -> tuple[str, tuple[int, ...]]:
    if not deck_ids:
        return "(null)", ()
    return "(" + ",".join("?" for _ in deck_ids) + ")", deck_ids


def _scheduler_date(col: Any) -> date:
    cutoff = getattr(col.sched, "day_cutoff", None)
    if callable(cutoff):
        cutoff = cutoff()
    if cutoff:
        return datetime.fromtimestamp(int(cutoff)).date() - timedelta(days=1)
    return date.today()


def _card_counts(
    col: Any, deck_ids: tuple[int, ...], include_suspended: bool
) -> tuple[int, int, int]:
    placeholders, args = _ids_sql(deck_ids)
    suspension_filter = "" if include_suspended else "and queue != -1"
    active = int(
        col.db.scalar(
            f"""
            select count(*) from cards
            where 1 = 1 {suspension_filter}
              and (case when odid = 0 then did else odid end) in {placeholders}
            """,
            *args,
        )
        or 0
    )
    unseen = int(
        col.db.scalar(
            f"""
            select count(*) from cards
            where type = 0 {suspension_filter}
              and (case when odid = 0 then did else odid end) in {placeholders}
            """,
            *args,
        )
        or 0
    )
    suspended_new = int(
        col.db.scalar(
            f"""
            select count(*) from cards
            where type = 0 and queue = -1
              and (case when odid = 0 then did else odid end) in {placeholders}
            """,
            *args,
        )
        or 0
    )
    return active, unseen, suspended_new


def _fallback_due(
    col: Any, deck_ids: tuple[int, ...], days: int
) -> SimulationSeries:
    placeholders, args = _ids_sql(deck_ids)
    today = int(getattr(col.sched, "today", 0))
    reviews = [0] * days
    for due, count in col.db.all(
        f"""
        select case when odid = 0 then due else odue end as home_due, count(*)
        from cards
        where type in (1, 2, 3) and queue != -1
          and (case when odid = 0 then due else odue end) < ?
          and (case when odid = 0 then did else odid end) in {placeholders}
        group by home_due
        """,
        today + days,
        *args,
    ):
        offset = min(days - 1, max(0, int(due) - today))
        reviews[offset] += int(count)
    intraday = int(
        col.db.scalar(
            f"""
            select count(*) from cards
            where queue = 1 and type in (1, 3)
              and (case when odid = 0 then did else odid end) in {placeholders}
            """,
            *args,
        )
        or 0
    )
    if reviews:
        reviews[0] += intraday
    return SimulationSeries(tuple(reviews), (0,) * days, (0.0,) * days)


def _fsrs_params(config: Any) -> list[float]:
    for name in ("fsrs_params_6", "fsrs_params_5", "fsrs_params_4"):
        values = list(_value(config, name, ()) or ())
        if values:
            return [float(value) for value in values]
    return []


def _desired_retention(state: Any, config: Any) -> float:
    limits = state.current_deck.limits
    if _has_field(limits, "desired_retention"):
        return float(limits.desired_retention)
    return float(config.desired_retention or 0.9)


def _simulate_group(
    col: Any,
    group: DeckGroup,
    days: int,
    new_limit: int,
    review_limit: int,
    include_suspended: bool,
) -> SimulationSeries:
    from anki.scheduler_pb2 import (  # type: ignore
        SimulateFsrsReviewRequest,
        SimulateFsrsReviewResponse,
    )

    config = group.config
    request = SimulateFsrsReviewRequest(
        params=_fsrs_params(config),
        desired_retention=_desired_retention(group.state, config),
        deck_size=group.suspended_new if include_suspended else 0,
        days_to_simulate=days,
        new_limit=max(0, new_limit),
        review_limit=max(0, review_limit),
        max_interval=int(config.maximum_review_interval),
        search=group.search,
        new_cards_ignore_review_limit=bool(
            group.state.new_cards_ignore_review_limit
        ),
        easy_days_percentages=list(config.easy_days_percentages),
        review_order=int(config.review_order),
        historical_retention=float(config.historical_retention or 0.9),
        learning_step_count=len(config.learn_steps),
        relearning_step_count=len(config.relearn_steps),
    )
    if int(config.leech_action) == 0:
        request.suspend_after_lapse_count = int(config.leech_threshold)

    raw = col._backend.simulate_fsrs_review_raw(request.SerializeToString())
    response = SimulateFsrsReviewResponse()
    response.ParseFromString(raw)
    return SimulationSeries(
        tuple(int(value) for value in response.daily_review_count),
        tuple(int(value) for value in response.daily_new_count),
        tuple(float(value) for value in response.daily_time_cost),
    )


def _deck_groups(
    col: Any, selected: Any, include_suspended: bool
) -> tuple[DeckGroup, ...]:
    selected_name = _deck_name(selected)
    descendants = [
        deck
        for deck in col.decks.all()
        if not _is_filtered(deck)
        and (
            _deck_name(deck) == selected_name
            or _deck_name(deck).startswith(f"{selected_name}::")
        )
    ]
    groups: list[DeckGroup] = []
    for deck in descendants:
        deck_ids = (_deck_id(deck),)
        active, unseen, suspended_new = _card_counts(
            col, deck_ids, include_suspended
        )
        state = col.decks.get_deck_configs_for_update(deck_ids[0])
        config = _config_for_state(state)
        search = f"did:{deck_ids[0]}"
        groups.append(
            DeckGroup(
                deck_name=_deck_name(deck),
                deck_ids=deck_ids,
                search=f"{search} -is:suspended",
                unseen=unseen,
                active=active,
                suspended_new=suspended_new,
                config=config,
                state=state,
            )
        )
    return tuple(groups)


def forecast_deck(
    col: Any,
    deck_id: int,
    days: int = 30,
    include_suspended: bool = False,
) -> dict[str, Any]:
    days = max(1, min(730, int(days)))
    selected = col.decks.get(deck_id)
    if not selected or _is_filtered(selected):
        raise ValueError("Simulate is available for regular decks only.")

    groups = _deck_groups(col, selected, include_suspended)
    all_ids = tuple(did for group in groups for did in group.deck_ids)
    active = sum(group.active for group in groups)
    unseen = sum(group.unseen for group in groups)
    introduced = max(0, active - unseen)

    selected_state = col.decks.get_deck_configs_for_update(deck_id)
    selected_name = _deck_name(selected)
    include_above = bool(selected_state.apply_all_parent_limits)
    shared_new_limit, shared_review_limit = _path_limits(
        col,
        selected_name,
        selected_name,
        include_above_selected=include_above,
    )
    today_new_limit, _today_review_limit = _path_limits(
        col,
        selected_name,
        selected_name,
        include_today=True,
        include_above_selected=include_above,
    )
    selected_search = (
        "(" + " or ".join(f"did:{did}" for did in all_ids) + ")"
        if all_ids
        else ""
    )
    introduced_today = len(
        col.find_cards(f"{selected_search} introduced:1")
    )
    today_capacity = max(0, today_new_limit - introduced_today)
    group_limits = [
        _path_limits(
            col,
            selected_name,
            group.deck_name,
            include_above_selected=include_above,
        )
        for group in groups
    ]
    new_allocations = allocate_limit(
        shared_new_limit,
        [group.unseen for group in groups],
        [limits[0] for limits in group_limits],
    )
    review_allocations = allocate_limit(
        shared_review_limit,
        [max(1, group.active - group.unseen) for group in groups],
        [limits[1] for limits in group_limits],
    )

    simulated: list[SimulationSeries] = []
    errors: list[str] = []
    fsrs_enabled = bool(selected_state.fsrs)
    if fsrs_enabled:
        for group, new_limit, review_limit in zip(
            groups, new_allocations, review_allocations
        ):
            try:
                simulated.append(
                    _simulate_group(
                        col,
                        group,
                        days,
                        new_limit,
                        review_limit,
                        include_suspended,
                    )
                )
            except Exception as error:
                errors.append(str(error))

    if simulated and len(simulated) == len(groups):
        series = aggregate_series(simulated, days)
        mode = "fsrs"
    else:
        scheduled = _fallback_due(col, all_ids, days)
        approximations: list[SimulationSeries] = []
        for group, future_limit in zip(groups, new_allocations):
            group_introduced_today = len(
                col.find_cards(f"{group.search} introduced:1")
            )
            group_today_capacity = max(
                0, future_limit - group_introduced_today
            )
            cards_left = group.unseen
            projected_new: list[int] = []
            for index in range(days):
                capacity = (
                    group_today_capacity if index == 0 else future_limit
                )
                introduced_on_day = min(capacity, cards_left)
                projected_new.append(introduced_on_day)
                cards_left -= introduced_on_day
            estimated_reviews = estimate_new_card_reviews(
                projected_new,
                len(group.config.learn_steps),
                int(group.config.graduating_interval_good),
                float(group.config.initial_ease),
            )
            approximations.append(
                SimulationSeries(
                    estimated_reviews,
                    tuple(projected_new),
                    (0.0,) * days,
                )
            )
        projected = aggregate_series(approximations, days)
        series = SimulationSeries(
            tuple(
                scheduled.reviews[index] + projected.reviews[index]
                for index in range(days)
            ),
            projected.new,
            scheduled.seconds,
        )
        mode = "estimated"

    end_date = introduced_by(
        unseen,
        shared_new_limit,
        start=_scheduler_date(col),
        today_capacity=today_capacity,
    )
    totals = [
        reviews + new for reviews, new in zip(series.reviews, series.new)
    ]
    forecast_date = _scheduler_date(col)
    summary_by_range = {
        str(length): summary(
            SimulationSeries(
                series.reviews[:length],
                series.new[:length],
                series.seconds[:length],
            ),
            shared_review_limit,
            start=forecast_date,
        )
        for length in (30, 60, 90, 180, 365)
        if length <= days
    }
    result_summary = summary(
        series, shared_review_limit, start=forecast_date
    )
    return {
        "deck_id": str(deck_id),
        "deck_name": _deck_name(selected),
        "days": days,
        "today": forecast_date.isoformat(),
        "mode": mode,
        "fsrs_enabled": fsrs_enabled,
        "include_suspended": include_suspended,
        "partial": bool(errors),
        "simulation_errors": errors,
        "active": active,
        "introduced": introduced,
        "remaining": unseen,
        "new_limit": shared_new_limit,
        "introduced_today": introduced_today,
        "today_new_remaining": today_capacity,
        "review_limit": shared_review_limit,
        "introduced_by": end_date.isoformat() if end_date else None,
        "series": {
            "reviews": list(series.reviews),
            "new": list(series.new),
            "total": totals,
            "minutes": [round(value / 60, 1) for value in series.seconds],
        },
        "summary": result_summary,
        "summary_by_range": summary_by_range,
        "assumption": (
            (
                "FSRS estimate using current deck settings and daily study. "
                "Parent-deck capacity is approximated across subdecks."
                if len(groups) > 1
                else "FSRS estimate using current deck settings and daily study."
            )
            if mode == "fsrs"
            else "Approximate forecast using current learning steps and "
            "Good-answer intervals; lapses are not included."
        )
        + (
            " Suspended new cards are modeled as if they become active; "
            "suspended reviews remain out of the workload."
            if include_suspended
            else ""
        ),
    }
