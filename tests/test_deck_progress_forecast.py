from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addons" / "deck_progress"
PACKAGE = "deck_progress_forecast_test"


def load_modules():
    package = types.ModuleType(PACKAGE)
    package.__path__ = [str(ADDON)]
    sys.modules[PACKAGE] = package

    loaded = {}
    for name in ("logic", "forecast"):
        spec = importlib.util.spec_from_file_location(
            f"{PACKAGE}.{name}", ADDON / f"{name}.py"
        )
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        loaded[name] = module
    return loaded["forecast"]


forecast = load_modules()


class Limits:
    new_today_active = False
    review_today_active = False

    def HasField(self, _name: str) -> bool:
        return False


class FakeDb:
    def scalar(self, query: str, *_args):
        if "queue = -1" in query:
            return 10
        if "type = 0" in query and "queue != -1" not in query:
            return 50
        if "type = 0" in query:
            return 40
        if "where 1 = 1" in query and "queue != -1" not in query:
            return 110
        if "queue != -1" in query:
            return 100
        if "queue = 1" in query:
            return 2
        raise AssertionError(query)

    def all(self, _query: str, *_args):
        return [(100, 10), (101, 12)]


def fake_state(*, ignore_review_limit: bool = True):
    config = types.SimpleNamespace(
        new_per_day=20,
        reviews_per_day=200,
        learn_steps=[1.0, 10.0],
        graduating_interval_good=1,
        initial_ease=2.5,
    )
    wrapped = types.SimpleNamespace(
        config=types.SimpleNamespace(id=1, config=config)
    )
    return types.SimpleNamespace(
        current_deck=types.SimpleNamespace(
            config_id=1,
            parent_config_ids=[],
            limits=Limits(),
        ),
        all_config=[wrapped],
        defaults=types.SimpleNamespace(config=config),
        apply_all_parent_limits=False,
        new_cards_ignore_review_limit=ignore_review_limit,
        fsrs=False,
    )


class FakeDecks:
    def __init__(self, state) -> None:
        self.state = state
        self.deck = {"id": 123, "name": "Biology", "conf": 1, "dyn": 0}

    def get(self, _deck_id: int):
        return self.deck

    def all(self):
        return [self.deck]

    def get_deck_configs_for_update(self, _deck_id: int):
        return self.state


class DeckProgressForecastTests(unittest.TestCase):
    def test_new_limit_is_capped_by_review_limit(self) -> None:
        state = fake_state(ignore_review_limit=False)
        config = state.all_config[0].config.config
        config.reviews_per_day = 12
        self.assertEqual(
            forecast._effective_limits(state, config),
            (12, 12),
        )

    def test_non_fsrs_fallback_is_clearly_labeled(self) -> None:
        state = fake_state()
        col = types.SimpleNamespace(
            decks=FakeDecks(state),
            db=FakeDb(),
            sched=types.SimpleNamespace(today=100),
            find_cards=lambda _query: [],
        )
        result = forecast.forecast_deck(col, 123, 30)
        self.assertEqual(result["mode"], "estimated")
        self.assertFalse(result["fsrs_enabled"])
        self.assertEqual(result["remaining"], 40)
        self.assertEqual(result["introduced"], 60)
        self.assertEqual(result["series"]["reviews"][:2], [32, 52])
        self.assertEqual(result["series"]["new"][:2], [20, 20])
        self.assertIn("Good-answer intervals", result["assumption"])

    def test_suspended_cards_can_be_included_in_progress(self) -> None:
        state = fake_state()
        col = types.SimpleNamespace(
            decks=FakeDecks(state),
            db=FakeDb(),
            sched=types.SimpleNamespace(today=100),
            find_cards=lambda _query: [],
        )
        result = forecast.forecast_deck(
            col, 123, 30, include_suspended=True
        )
        self.assertEqual(result["active"], 110)
        self.assertEqual(result["remaining"], 50)
        self.assertTrue(result["include_suspended"])
        self.assertIn("Suspended new cards", result["assumption"])


if __name__ == "__main__":
    unittest.main()
