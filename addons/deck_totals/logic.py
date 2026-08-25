"""Pure counting helpers for Deck Totals."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DeckSpec:
    deck_id: int
    name: str
    filtered: bool
    children: tuple["DeckSpec", ...] = ()


@dataclass(frozen=True)
class TotalsResult:
    totals: dict[int, int | None]
    browse_queries: dict[int, str]
    errors: tuple[str, ...] = ()


def quote_deck_name(name: str) -> str:
    escaped = name.replace("\\", "\\\\").replace('"', '\\"')
    return f'deck:"{escaped}"'


def filtered_searches(deck: Any) -> list[str]:
    terms = deck.get("terms") if isinstance(deck, dict) else getattr(deck, "terms", None)
    searches: list[str] = []
    for term in terms or []:
        if isinstance(term, (list, tuple)):
            search = str(term[0] or "") if term else ""
        elif isinstance(term, dict):
            search = str(term.get("search") or "")
        else:
            search = str(getattr(term, "search", "") or "")
        if search.strip():
            searches.append(search)
    return searches


def criteria_query(searches: list[str]) -> str:
    if len(searches) == 1:
        return searches[0]
    return " or ".join(f"({search})" for search in searches)


def home_counts(col: Any) -> dict[int, int]:
    """Count cards by home deck, including cards borrowed by filtered decks."""
    own: dict[int, int] = {}
    for did, count in col.db.all(
        """
        select case when odid = 0 then did else odid end as home_did, count(*)
        from cards
        group by home_did
        """
    ):
        own[int(did)] = int(count)
    return own


def _filtered_total(col: Any, spec: DeckSpec) -> tuple[int | None, str | None, str | None]:
    deck = col.decks.get(spec.deck_id) or {}
    searches = filtered_searches(deck)
    if not searches:
        return None, None, f"{spec.name or spec.deck_id}: no filtered-deck search"

    query = criteria_query(searches)
    try:
        card_ids: set[int] = set()
        for search in searches:
            card_ids.update(int(card_id) for card_id in col.find_cards(search))
    except Exception as error:
        return None, query, f"{spec.name or spec.deck_id}: {error}"
    return len(card_ids), query, None


def compute_totals(col: Any, roots: tuple[DeckSpec, ...]) -> TotalsResult:
    """Compute display totals and the exact Browse query for each deck."""
    own = home_counts(col)
    totals: dict[int, int | None] = {}
    queries: dict[int, str] = {}
    errors: list[str] = []

    def walk(spec: DeckSpec) -> int:
        child_sum = 0
        for child in spec.children:
            child_total = walk(child)
            if not child.filtered:
                child_sum += child_total

        if spec.filtered:
            total, query, error = _filtered_total(col, spec)
            totals[spec.deck_id] = total
            if query:
                queries[spec.deck_id] = query
            if error:
                errors.append(error)
            return 0

        total = own.get(spec.deck_id, 0) + child_sum
        totals[spec.deck_id] = total
        try:
            full_name = col.decks.name(spec.deck_id) or spec.name
        except Exception:
            full_name = spec.name
        queries[spec.deck_id] = (
            quote_deck_name(full_name) if full_name else f"did:{spec.deck_id}"
        )
        return total

    for root in roots:
        walk(root)

    return TotalsResult(totals=totals, browse_queries=queries, errors=tuple(errors))
