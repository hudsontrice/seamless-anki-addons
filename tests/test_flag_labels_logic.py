from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGIC = ROOT / "addons" / "flag_labels" / "logic.py"

spec = importlib.util.spec_from_file_location("flag_labels_logic_test", LOGIC)
assert spec and spec.loader
logic = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = logic
spec.loader.exec_module(logic)


class FlagLabelsLogicTests(unittest.TestCase):
    def test_normalize_labels_keeps_all_flags_and_trims_words(self) -> None:
        labels = logic.normalize_labels(
            {"2": "  must   learn  ", "7": "needs correction", "9": "nope"}
        )
        self.assertEqual(labels[2], "must learn")
        self.assertEqual(labels[7], "needs correction")
        self.assertEqual(labels[1], "")
        self.assertNotIn(9, labels)

    def test_defaults_fill_empty_config_only(self) -> None:
        empty = logic.normalize_labels({}, logic.DEFAULT_LABELS)
        self.assertEqual(empty[2], "must learn")
        self.assertEqual(empty[7], "needs correction")
        cleared = logic.normalize_labels({"2": "", "7": ""}, logic.DEFAULT_LABELS)
        self.assertEqual(cleared[2], "")
        self.assertEqual(cleared[7], "")

    def test_reviewer_state_omits_blank_flags(self) -> None:
        state = logic.reviewer_state({1: "", 2: "must learn", 7: "needs correction"})
        self.assertEqual(state["labels"], {"2": "must learn", "7": "needs correction"})
        self.assertEqual(state["queries"]["7"], "flag:7")
        self.assertNotIn("1", state["labels"])

    def test_save_labels_preserves_other_config(self) -> None:
        config = logic.save_labels(
            {"sync_anki_flag_names": True, "labels": {"2": "old"}},
            {2: "must learn", 7: "needs correction"},
        )
        self.assertTrue(config["sync_anki_flag_names"])
        self.assertEqual(config["labels"]["2"], "must learn")
        self.assertEqual(config["labels"]["1"], "")
        self.assertEqual(config["labels"]["7"], "needs correction")

    def test_anki_renames_and_cleared_flags(self) -> None:
        new = {1: "", 2: "must learn", 7: "needs correction"}
        current = {2: "Orange", 7: "needs correction"}
        self.assertEqual(logic.anki_renames(new, current), ((2, "must learn"),))
        self.assertEqual(
            logic.cleared_flags({2: "must learn", 7: "needs correction"}, {2: "", 7: "needs correction"}),
            (2,),
        )

    def test_shortcut_hint_matches_platform(self) -> None:
        self.assertEqual(logic.shortcut_hint(2, mac=True), "Orange (⌘2)")
        self.assertEqual(logic.shortcut_hint(7, mac=False), "Purple (Ctrl+7)")

    def test_card_screen_detection(self) -> None:
        self.assertTrue(logic.is_card_screen(type("Reviewer", (), {})()))
        self.assertTrue(logic.is_card_screen(type("Previewer", (), {})()))
        self.assertFalse(logic.is_card_screen(type("DeckBrowser", (), {})()))


if __name__ == "__main__":
    unittest.main()
