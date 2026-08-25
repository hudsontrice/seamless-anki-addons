from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "addons" / "deck_totals" / "logic.py"
SPEC = importlib.util.spec_from_file_location("deck_totals_logic", MODULE_PATH)
assert SPEC and SPEC.loader
logic = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = logic
SPEC.loader.exec_module(logic)


class FakeDb:
    def __init__(self, rows: list[tuple[int, int]]) -> None:
        self.rows = rows
        self.queries: list[str] = []

    def all(self, query: str) -> list[tuple[int, int]]:
        self.queries.append(query)
        return self.rows


class FakeDecks:
    def __init__(self, decks: dict[int, dict], names: dict[int, str]) -> None:
        self.decks = decks
        self.names = names

    def get(self, did: int) -> dict:
        return self.decks.get(did, {})

    def name(self, did: int) -> str:
        return self.names.get(did, "")


class FakeCollection:
    def __init__(
        self,
        *,
        rows: list[tuple[int, int]],
        decks: dict[int, dict],
        names: dict[int, str],
        searches: dict[str, list[int] | Exception],
    ) -> None:
        self.db = FakeDb(rows)
        self.decks = FakeDecks(decks, names)
        self.searches = searches

    def find_cards(self, search: str) -> list[int]:
        result = self.searches[search]
        if isinstance(result, Exception):
            raise result
        return result


class DeckTotalsLogicTests(unittest.TestCase):
    def test_quote_deck_name_escapes_search_syntax(self) -> None:
        self.assertEqual(
            logic.quote_deck_name('Course "A"\\Week 1'),
            'deck:"Course \\"A\\"\\\\Week 1"',
        )

    def test_filtered_searches_supports_legacy_and_object_terms(self) -> None:
        class Term:
            search = "tag:object"

        deck = {
            "terms": [
                ["tag:list", 100, 0],
                {"search": "tag:dict"},
                Term(),
                ["", 100, 0],
            ]
        }
        self.assertEqual(
            logic.filtered_searches(deck),
            ["tag:list", "tag:dict", "tag:object"],
        )

    def test_home_counts_attributes_filtered_cards_to_home_deck(self) -> None:
        col = FakeCollection(rows=[(10, 7), (20, 3)], decks={}, names={}, searches={})
        self.assertEqual(logic.home_counts(col), {10: 7, 20: 3})
        self.assertIn("case when odid = 0 then did else odid end", col.db.queries[0])

    def test_regular_rollup_excludes_filtered_child_and_unions_searches(self) -> None:
        filtered = logic.DeckSpec(30, "Filtered", True)
        regular_child = logic.DeckSpec(20, "Parent::Child", False)
        parent = logic.DeckSpec(10, "Parent", False, (regular_child, filtered))
        col = FakeCollection(
            rows=[(10, 2), (20, 3)],
            decks={30: {"terms": [["tag:a", 100, 0], ["tag:b", 100, 0]]}},
            names={10: "Parent", 20: "Parent::Child"},
            searches={"tag:a": [1, 2], "tag:b": [2, 3]},
        )

        result = logic.compute_totals(col, (parent,))

        self.assertEqual(result.totals, {20: 3, 30: 3, 10: 5})
        self.assertEqual(result.browse_queries[10], 'deck:"Parent"')
        self.assertEqual(result.browse_queries[30], "(tag:a) or (tag:b)")
        self.assertEqual(result.errors, ())

    def test_invalid_filtered_search_is_unavailable_not_physical_count(self) -> None:
        spec = logic.DeckSpec(30, "Broken Filter", True)
        col = FakeCollection(
            rows=[(30, 99)],
            decks={30: {"terms": [["tag:broken", 100, 0]]}},
            names={},
            searches={"tag:broken": ValueError("invalid search")},
        )

        result = logic.compute_totals(col, (spec,))

        self.assertIsNone(result.totals[30])
        self.assertEqual(result.browse_queries[30], "tag:broken")
        self.assertIn("invalid search", result.errors[0])


if __name__ == "__main__":
    unittest.main()
