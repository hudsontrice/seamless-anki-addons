from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addons" / "flag_labels"


class Hooks:
    def __init__(self) -> None:
        self.webview_will_set_content: list = []
        self.reviewer_did_show_question: list = []
        self.profile_will_close: list = []


class Signal:
    def __init__(self) -> None:
        self.slots: list = []

    def connect(self, fn) -> None:
        self.slots.append(fn)


class FakeAction:
    def __init__(self, text="", parent=None) -> None:
        self._text = text
        self.triggered = Signal()

    def text(self) -> str:
        return self._text


class FakeMenu:
    def __init__(self) -> None:
        self.added: list = []

    def addAction(self, action) -> None:
        self.added.append(action)


class AddonManager:
    def __init__(self) -> None:
        self.config_action = None
        self.web_exports = None
        self.written = None

    def getConfig(self, _module: str) -> dict:
        return {
            "labels": {"2": "must learn", "7": "needs correction"},
            "sync_anki_flag_names": True,
        }

    def writeConfig(self, _module: str, config: dict) -> None:
        self.written = config

    def setWebExports(self, _module: str, pattern: str) -> None:
        self.web_exports = pattern

    def setConfigAction(self, _module: str, fn) -> None:
        self.config_action = fn

    def addonFromModule(self, _module: str) -> str:
        return "flag_labels"


class WebContent:
    def __init__(self) -> None:
        self.css: list[str] = []
        self.js: list[str] = []
        self.head = ""


def load_entrypoint():
    aqt = types.ModuleType("aqt")
    aqt.gui_hooks = Hooks()
    menu = FakeMenu()
    manager = AddonManager()
    aqt.mw = types.SimpleNamespace(
        addonManager=manager,
        col=None,
        form=types.SimpleNamespace(menuTools=menu),
        reviewer=None,
        flags=None,
    )

    qt = types.ModuleType("aqt.qt")
    qt.QAction = FakeAction

    utils = types.ModuleType("aqt.utils")
    utils.qconnect = lambda signal, fn: signal.connect(fn)

    fake_modules = {
        "aqt": aqt,
        "aqt.qt": qt,
        "aqt.utils": utils,
    }
    module_name = "flag_labels_entrypoint_test"
    spec = importlib.util.spec_from_file_location(
        module_name,
        ADDON / "__init__.py",
        submodule_search_locations=[str(ADDON)],
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    module.__package__ = "flag_labels_pkg"
    package = types.ModuleType("flag_labels_pkg")
    package.__path__ = [str(ADDON)]
    fake_modules[module_name] = module
    fake_modules["flag_labels_pkg"] = package

    logic_spec = importlib.util.spec_from_file_location(
        "flag_labels_pkg.logic",
        ADDON / "logic.py",
    )
    assert logic_spec and logic_spec.loader
    logic = importlib.util.module_from_spec(logic_spec)
    fake_modules["flag_labels_pkg.logic"] = logic

    with patch.dict(sys.modules, fake_modules):
        logic_spec.loader.exec_module(logic)
        spec.loader.exec_module(module)
    return module, aqt, menu, manager


class FlagLabelsEntrypointTests(unittest.TestCase):
    def test_import_registers_menu_config_and_hooks(self) -> None:
        _, aqt, menu, manager = load_entrypoint()
        self.assertEqual(len(aqt.gui_hooks.webview_will_set_content), 1)
        self.assertEqual(len(aqt.gui_hooks.reviewer_did_show_question), 1)
        self.assertEqual(len(aqt.gui_hooks.profile_will_close), 1)
        self.assertEqual(len(menu.added), 1)
        self.assertEqual(menu.added[0].text(), "Flag Labels...")
        self.assertTrue(callable(manager.config_action))
        self.assertEqual(manager.web_exports, r"web/.*(js|css)")

    def test_reviewer_webview_gets_overlay_assets(self) -> None:
        module, _, _, _ = load_entrypoint()
        content = WebContent()
        module._on_webview_will_set_content(content, type("Reviewer", (), {})())
        self.assertTrue(any(path.endswith("/web/labels.css") for path in content.css))
        self.assertTrue(any(path.endswith("/web/labels.js") for path in content.js))
        self.assertIn("simply-flag-labels-data", content.head)
        self.assertIn("needs correction", content.head)

        skipped = WebContent()
        module._on_webview_will_set_content(skipped, type("DeckBrowser", (), {})())
        self.assertEqual(skipped.css, [])
        self.assertEqual(skipped.head, "")

    def test_web_script_draws_left_of_flag(self) -> None:
        script = (ADDON / "web" / "labels.js").read_text()
        css = (ADDON / "web" / "labels.css").read_text()
        self.assertIn("simplyFlagLabelsDraw", script)
        self.assertIn("_drawFlag", script)
        self.assertIn("simply-flag-label", css)
        self.assertIn("inset-inline-end", css)
        self.assertIn("align-items: center", css)
        self.assertIn("height: 30px", css)


if __name__ == "__main__":
    unittest.main()
