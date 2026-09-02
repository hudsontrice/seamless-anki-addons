from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addons" / "deck_progress"


class Hooks:
    def __init__(self) -> None:
        self.deck_browser_will_show_options_menu: list = []
        self.profile_will_close: list = []


class AddonManager:
    def getConfig(self, _module: str) -> dict:
        return {"show_menu_item": True, "target_dates": {}}

    def setWebExports(self, _module: str, _pattern: str) -> None:
        pass


class QAction:
    def __init__(self, text: str, _parent) -> None:
        self.text = text
        self.triggered = types.SimpleNamespace(callback=None)


class QMenu:
    def __init__(self, actions=None) -> None:
        self._actions = list(actions or [])

    def actions(self):
        return list(self._actions)

    def insertAction(self, before, action) -> None:
        self._actions.insert(self._actions.index(before), action)

    def addAction(self, action) -> None:
        self._actions.append(action)


def load_entrypoint(filtered: bool = False):
    aqt = types.ModuleType("aqt")
    aqt.gui_hooks = Hooks()
    aqt.mw = types.SimpleNamespace(
        addonManager=AddonManager(),
        col=types.SimpleNamespace(
            decks=types.SimpleNamespace(
                get=lambda _did: {"id": 123, "name": "Test", "dyn": filtered}
            )
        ),
    )

    qt = types.ModuleType("aqt.qt")
    qt.QAction = QAction
    qt.QMenu = QMenu

    utils = types.ModuleType("aqt.utils")
    utils.qconnect = lambda signal, callback: setattr(
        signal, "callback", callback
    )
    utils.showWarning = lambda *args, **kwargs: None
    utils.tr = types.SimpleNamespace(actions_options=lambda: "Options")

    fake_modules = {
        "aqt": aqt,
        "aqt.qt": qt,
        "aqt.utils": utils,
    }
    module_name = "deck_progress_entrypoint_test"
    spec = importlib.util.spec_from_file_location(
        module_name,
        ADDON / "__init__.py",
        submodule_search_locations=[str(ADDON)],
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    fake_modules[module_name] = module
    with patch.dict(sys.modules, fake_modules):
        spec.loader.exec_module(module)
    return module, aqt


class DeckProgressEntrypointTests(unittest.TestCase):
    def test_web_script_waits_for_dialog_dom(self) -> None:
        script = (ADDON / "web" / "simulate.js").read_text()
        self.assertIn('document.addEventListener("DOMContentLoaded"', script)
        self.assertNotIn('type="date"', script)
        self.assertIn('id="range-select"', script)
        self.assertIn('pycmd("range:" + choice.key)', script)
        self.assertIn('pycmd("choose_target")', script)
        self.assertIn(
            'root = document.getElementById("deck-progress");',
            script,
        )

    def test_import_registers_options_menu_hook(self) -> None:
        _, aqt = load_entrypoint()
        self.assertEqual(
            len(aqt.gui_hooks.deck_browser_will_show_options_menu), 1
        )
        self.assertEqual(len(aqt.gui_hooks.profile_will_close), 1)

    def test_regular_deck_gets_simulate_below_options(self) -> None:
        module, _ = load_entrypoint()
        rename = QAction("Rename", None)
        options = QAction("Options", None)
        export = QAction("Export", None)
        delete = QAction("Delete", None)
        menu = QMenu([rename, options, export, delete])
        module._on_options_menu(menu, 123)
        actions = menu.actions()
        self.assertEqual(
            [action.text for action in actions],
            ["Rename", "Options", "Simulate", "Export", "Delete"],
        )
        self.assertIsNotNone(actions[2].triggered.callback)

    def test_filtered_deck_does_not_get_simulate(self) -> None:
        module, _ = load_entrypoint(filtered=True)
        menu = QMenu()
        module._on_options_menu(menu, 123)
        self.assertEqual(menu.actions(), [])


if __name__ == "__main__":
    unittest.main()
