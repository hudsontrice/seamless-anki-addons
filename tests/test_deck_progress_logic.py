from __future__ import annotations

import importlib.util
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGIC = ROOT / "addons" / "deck_progress" / "logic.py"

spec = importlib.util.spec_from_file_location("deck_progress_logic_test", LOGIC)
assert spec and spec.loader
logic = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = logic
spec.loader.exec_module(logic)


class DeckProgressLogicTests(unittest.TestCase):
    def test_introduced_by_uses_inclusive_start_date(self) -> None:
        start = date(2026, 8, 25)
        self.assertEqual(
            logic.introduced_by(41, 20, start),
            date(2026, 8, 27),
        )
        self.assertEqual(logic.introduced_by(0, 20, start), start)
        self.assertIsNone(logic.introduced_by(10, 0, start))
        self.assertEqual(
            logic.introduced_by(21, 20, start, today_capacity=5),
            date(2026, 8, 26),
        )

    def test_required_daily_uses_inclusive_target_date(self) -> None:
        start = date(2026, 8, 25)
        self.assertEqual(
            logic.required_daily(100, date(2026, 8, 29), start),
            20,
        )
        self.assertIsNone(
            logic.required_daily(100, date(2026, 8, 24), start)
        )

    def test_allocate_limit_respects_shared_limit_and_caps(self) -> None:
        allocation = logic.allocate_limit(20, [75, 25], [30, 4])
        self.assertEqual(sum(allocation), 20)
        self.assertLessEqual(allocation[0], 30)
        self.assertEqual(allocation[1], 4)

    def test_aggregate_and_summary_report_peak_and_limit(self) -> None:
        first = logic.SimulationSeries(
            reviews=(10, 30, 20),
            new=(5, 5, 5),
            seconds=(60.0, 120.0, 90.0),
        )
        second = logic.SimulationSeries(
            reviews=(3, 4, 5),
            new=(2, 2, 2),
            seconds=(30.0, 30.0, 30.0),
        )
        aggregate = logic.aggregate_series([first, second], 3)
        self.assertEqual(aggregate.reviews, (13, 34, 25))
        self.assertEqual(aggregate.new, (7, 7, 7))

        result = logic.summary(
            aggregate,
            review_limit=30,
            start=date(2026, 8, 25),
        )
        self.assertEqual(result["peak"], 41)
        self.assertEqual(result["peak_date"], "2026-08-26")
        self.assertEqual(result["days_over_limit"], 1)

    def test_estimate_new_reviews_creates_follow_up_work(self) -> None:
        result = logic.estimate_new_card_reviews(
            daily_new=[10, 10, 0, 0, 0],
            learning_steps=2,
            graduating_interval=1,
            initial_ease=2.5,
        )
        self.assertEqual(result[:3], (10, 20, 10))


if __name__ == "__main__":
    unittest.main()
