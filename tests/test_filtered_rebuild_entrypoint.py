from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addons" / "filtered_deck_tools"


class Hooks:
    def __init__(self) -> None:
        self.deck_browser_will_render_content: list = []
        self.deck_browser_did_render: list = []
        self.webview_will_set_content: list = []
        self.webview_did_receive_js_message: list = []
        self.deck_browser_will_show_options_menu: list = []


class AddonManager:
    def getConfig(self, _module: str) -> dict:
        return {"show_hover_icon": True, "add_gear_menu_item": True}

    def setWebExports(self, _module: str, _pattern: str) -> None:
        pass


class Translation:
    def actions_rebuild(self) -> str:
        return "Rebuild"


class FakeOperation:
    def __init__(self) -> None:
        self.success_callback = None
        self.failure_callback = None
        self.started = False

    def success(self, callback):
        self.success_callback = callback
        return self

    def failure(self, callback):
        self.failure_callback = callback
        return self

    def run_in_background(self) -> None:
        self.started = True


def load_entrypoint():
    operation = FakeOperation()

    anki = types.ModuleType("anki")
    decks = types.ModuleType("anki.decks")
    decks.DeckId = int

    aqt = types.ModuleType("aqt")
    aqt.gui_hooks = Hooks()
    aqt.mw = types.SimpleNamespace(
        addonManager=AddonManager(),
        col=types.SimpleNamespace(
            decks=types.SimpleNamespace(get=lambda did: {"id": did, "dyn": 1})
        ),
    )

    deckbrowser = types.ModuleType("aqt.deckbrowser")
    deckbrowser.DeckBrowser = type("DeckBrowser", (), {})

    scheduling = types.ModuleType("aqt.operations.scheduling")
    scheduling.rebuild_filtered_deck = lambda **kwargs: operation

    qt = types.ModuleType("aqt.qt")
    qt.QAction = type("QAction", (), {})
    qt.QMenu = type("QMenu", (), {})

    utils = types.ModuleType("aqt.utils")
    utils.qconnect = lambda *args, **kwargs: None
    utils.showWarning = lambda *args, **kwargs: None
    utils.tooltip = lambda *args, **kwargs: None
    utils.tr = Translation()

    fake_modules = {
        "anki": anki,
        "anki.decks": decks,
        "aqt": aqt,
        "aqt.deckbrowser": deckbrowser,
        "aqt.operations.scheduling": scheduling,
        "aqt.qt": qt,
        "aqt.utils": utils,
    }

    module_name = "filtered_rebuild_entrypoint_test"
    spec = importlib.util.spec_from_file_location(module_name, ADDON / "__init__.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    fake_modules[module_name] = module
    with patch.dict(sys.modules, fake_modules):
        spec.loader.exec_module(module)
    return module, aqt, operation


class FilteredRebuildEntrypointTests(unittest.TestCase):
    def test_import_registers_expected_hooks(self) -> None:
        _, aqt, _ = load_entrypoint()
        self.assertEqual(len(aqt.gui_hooks.deck_browser_will_render_content), 1)
        self.assertEqual(len(aqt.gui_hooks.deck_browser_did_render), 1)
        self.assertEqual(len(aqt.gui_hooks.webview_will_set_content), 1)
        self.assertEqual(len(aqt.gui_hooks.webview_did_receive_js_message), 1)
        self.assertEqual(len(aqt.gui_hooks.deck_browser_will_show_options_menu), 1)

    def test_rebuild_uses_modern_background_operation(self) -> None:
        module, _, operation = load_entrypoint()

        module._rebuild(123)

        self.assertTrue(operation.started)
        self.assertIsNotNone(operation.success_callback)
        self.assertIsNotNone(operation.failure_callback)

    def test_payload_uses_localized_label_and_filtered_ids(self) -> None:
        module, _, _ = load_entrypoint()
        module._last_ids = [123]
        self.assertEqual(
            module._payload(),
            {"ids": [123], "labels": {"rebuild": "Rebuild"}},
        )


if __name__ == "__main__":
    unittest.main()
