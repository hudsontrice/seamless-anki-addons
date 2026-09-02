from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addons" / "review_calendar"


class Hooks:
    def __init__(self) -> None:
        self.deck_browser_will_render_content: list = []
        self.deck_browser_did_render: list = []
        self.overview_will_render_content: list = []
        self.overview_did_refresh: list = []
        self.webview_will_set_content: list = []
        self.webview_did_receive_js_message: list = []


class AddonManager:
    def getConfig(self, _module: str) -> dict:
        return {
            "show_on_deck_browser": True,
            "show_on_overview": True,
            "show_stats": True,
            "open_browser_on_click": True,
            "exclude_reschedules": True,
            "history_days": 365,
            "forecast_days": 30,
            "week_start": 1,
        }

    def setWebExports(self, _module: str, _pattern: str) -> None:
        pass

    def addonFromModule(self, _module: str) -> str:
        return "review_calendar"

    def writeConfig(self, _module: str, _config: dict) -> None:
        pass


def load_entrypoint():
    aqt = types.ModuleType("aqt")
    aqt.gui_hooks = Hooks()
    aqt.mw = types.SimpleNamespace(addonManager=AddonManager(), col=None)
    aqt.dialogs = types.SimpleNamespace(open=lambda *a, **k: None)

    deckbrowser = types.ModuleType("aqt.deckbrowser")
    deckbrowser.DeckBrowser = type("DeckBrowser", (), {})

    overview = types.ModuleType("aqt.overview")
    overview.Overview = type("Overview", (), {})

    operations = types.ModuleType("aqt.operations")
    operations.QueryOp = type("QueryOp", (), {})

    utils = types.ModuleType("aqt.utils")
    utils.showWarning = lambda *args, **kwargs: None

    activity = types.ModuleType("review_calendar_activity")
    # Load real activity/logic as package siblings via path.
    fake_modules = {
        "aqt": aqt,
        "aqt.deckbrowser": deckbrowser,
        "aqt.overview": overview,
        "aqt.operations": operations,
        "aqt.utils": utils,
    }
    module_name = "review_calendar_entrypoint_test"
    spec = importlib.util.spec_from_file_location(
        module_name,
        ADDON / "__init__.py",
        submodule_search_locations=[str(ADDON)],
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    fake_modules[module_name] = module
    with patch.dict(sys.modules, fake_modules):
        # Ensure package name resolution for relative imports.
        package = types.ModuleType("review_calendar_pkg")
        package.__path__ = [str(ADDON)]
        sys.modules["review_calendar_pkg"] = package
        # Relative imports need __package__
        module.__package__ = "review_calendar_pkg"
        # Preload activity and logic under package
        for name in ("logic", "activity"):
            sub_spec = importlib.util.spec_from_file_location(
                f"review_calendar_pkg.{name}",
                ADDON / f"{name}.py",
            )
            assert sub_spec and sub_spec.loader
            sub = importlib.util.module_from_spec(sub_spec)
            sys.modules[f"review_calendar_pkg.{name}"] = sub
            sub_spec.loader.exec_module(sub)
        spec.loader.exec_module(module)
    return module, aqt


class ReviewCalendarEntrypointTests(unittest.TestCase):
    def test_web_script_uses_anki_day_browse(self) -> None:
        script = (ADDON / "web" / "calendar.js").read_text()
        self.assertIn("simplyReviewCalendarBrowse:", script)
        self.assertIn("simplyReviewCalendarWeek:", script)
        self.assertIn("simplyReviewCalendarLoad:", script)
        self.assertIn("simplyReviewCalendarConfig:", script)
        self.assertIn("range_mode", script)
        self.assertIn("alternate_months", script)
        self.assertIn("color_theme", script)
        self.assertIn("due_theme", script)
        self.assertIn("data-due-theme", script)
        self.assertIn("simplyReviewCalendarRender", script)

    def test_import_registers_hooks(self) -> None:
        _, aqt = load_entrypoint()
        self.assertEqual(len(aqt.gui_hooks.deck_browser_will_render_content), 1)
        self.assertEqual(len(aqt.gui_hooks.deck_browser_did_render), 1)
        self.assertEqual(len(aqt.gui_hooks.overview_will_render_content), 1)
        self.assertEqual(len(aqt.gui_hooks.webview_will_set_content), 1)
        self.assertEqual(len(aqt.gui_hooks.webview_did_receive_js_message), 1)


if __name__ == "__main__":
    unittest.main()
