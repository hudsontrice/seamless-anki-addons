from __future__ import annotations

import importlib.util
import sys
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGIC = ROOT / "addons" / "review_calendar" / "logic.py"

spec = importlib.util.spec_from_file_location("review_calendar_logic_test", LOGIC)
assert spec and spec.loader
logic = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = logic
spec.loader.exec_module(logic)


class ReviewCalendarLogicTests(unittest.TestCase):
    def test_anki_day_offset_matches_stats_truncation(self) -> None:
        cutoff = 1_700_000_000
        self.assertEqual(logic.anki_day_offset((cutoff - 1) * 1000, cutoff), 0)
        self.assertEqual(logic.anki_day_offset((cutoff - 43200) * 1000, cutoff), 0)
        self.assertEqual(logic.anki_day_offset((cutoff - 86400) * 1000, cutoff), -1)
        self.assertEqual(
            logic.anki_day_offset((cutoff - 86400 + 1) * 1000, cutoff), 0
        )

    def test_bucket_and_streaks_follow_review_heatmap(self) -> None:
        cutoff = 1_700_086_400
        stamps = [
            (cutoff - 1) * 1000,
            (cutoff - 86400 + 10) * 1000,
            (cutoff - 86400 - 1) * 1000,
            (cutoff - 3 * 86400 + 10) * 1000,
        ]
        counts = logic.bucket_reviews(stamps, cutoff)
        self.assertEqual(counts[0], 2)
        self.assertEqual(counts[-1], 1)
        self.assertEqual(counts[-2], 1)
        current, longest = logic.compute_streaks(tuple(counts), today=0)
        self.assertEqual(current, 3)
        self.assertEqual(longest, 3)

    def test_current_streak_breaks_when_last_active_before_yesterday(self) -> None:
        current, longest = logic.compute_streaks((-5, -4, -3), today=0)
        self.assertEqual(current, 0)
        self.assertEqual(longest, 3)

    def test_summarize_and_forecast_merge(self) -> None:
        history = {0: 10, -1: 5, -2: 5}
        forecast = {0: 99, 1: 20, 2: 3}
        merged = logic.merge_forecast(history, forecast)
        self.assertEqual(merged[0], 10)
        self.assertEqual(merged[1], 20)
        stats = logic.summarize(merged)
        self.assertEqual(stats.streak_current, 3)
        self.assertEqual(stats.daily_average, 7)
        self.assertEqual(stats.percent_active, 100)

    def test_forecast_does_not_fill_today(self) -> None:
        merged = logic.merge_forecast({}, {0: 2, 1: 5})
        self.assertNotIn(0, merged)
        self.assertEqual(merged[1], 5)

    def test_today_iso_uses_anki_day_start_not_next_rollover(self) -> None:
        # 4am local rollover: cutoff-1 is tomorrow morning; the Anki day is yesterday.
        cutoff = int(datetime(2026, 8, 26, 4, 0, 0).timestamp())
        labeled = logic.today_iso_for_cutoff(cutoff)
        started = datetime.fromtimestamp(cutoff - 86400).date().isoformat()
        next_morning = datetime.fromtimestamp(cutoff - 1).date().isoformat()
        self.assertEqual(labeled, started)
        self.assertNotEqual(labeled, next_morning)

    def test_build_report_labels_and_intensity(self) -> None:
        cutoff = 1_700_086_400
        report = logic.build_report(
            {0: 40, -1: 10},
            cutoff,
            history_days=7,
            forecast_days=1,
            week_start=1,
            rollover_hour=4,
            range_mode="rolling",
        )
        self.assertEqual(report.today_iso, logic.today_iso_for_cutoff(cutoff))
        self.assertEqual(report.week_start, 1)
        self.assertEqual(len(report.days), 7)
        self.assertEqual(report.days[0].offset, -3)
        self.assertEqual(report.days[-1].offset, 3)
        self.assertEqual(logic.intensity(40, 40), 4)
        self.assertEqual(logic.intensity(0, 40), 0)

    def test_due_days_use_review_max_for_intensity(self) -> None:
        cutoff = 1_700_086_400
        report = logic.build_report(
            {0: 10, 1: 40, -1: 8},
            cutoff,
            history_days=7,
            range_mode="rolling",
        )
        self.assertEqual(report.max_count, 10)
        due = next(day for day in report.days if day.offset == 1)
        self.assertEqual(due.kind, "due")
        self.assertEqual(due.count, 40)
        self.assertEqual(logic.intensity(due.count, report.max_count), 4)

    def test_rolling_window_centers_today(self) -> None:
        start, stop = logic.window_offsets(
            "2026-08-25",
            range_mode="rolling",
            history_days=365,
        )
        self.assertEqual(start, -182)
        self.assertEqual(stop, 182)
        self.assertEqual(-start, stop)

    def test_year_window_is_calendar_year(self) -> None:
        start, stop = logic.window_offsets(
            "2026-08-25",
            range_mode="year",
        )
        self.assertEqual(start, -236)  # days since Jan 1
        self.assertEqual(stop, 128)  # days until Dec 31
        report = logic.build_report(
            {},
            1_700_086_400,
            range_mode="year",
            history_days=365,
            forecast_days=30,
        )
        self.assertTrue(report.days[0].iso_date.endswith("-01-01"))
        self.assertTrue(report.days[-1].iso_date.endswith("-12-31"))
        self.assertEqual(report.days[0].iso_date[:4], report.today_iso[:4])
        self.assertEqual(report.days[-1].iso_date[:4], report.today_iso[:4])

    def test_extend_window_to_simulate_target(self) -> None:
        start, stop = logic.window_offsets(
            "2026-08-25",
            range_mode="rolling",
            history_days=365,
            extend_to_offset=400,
        )
        self.assertEqual(start, -182)
        self.assertEqual(stop, 400)
        self.assertEqual(logic.offset_for_iso("2026-08-25", "2027-09-29"), 400)


if __name__ == "__main__":
    unittest.main()
