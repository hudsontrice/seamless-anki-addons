from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addons" / "deck_totals"


class Hooks:
    def __init__(self) -> None:
        self.deck_browser_will_render_content: list = []
        self.deck_browser_did_render: list = []
        self.webview_will_set_content: list = []
        self.webview_did_receive_js_message: list = []


class AddonManager:
    def getConfig(self, _module: str) -> dict:
        return {
            "show_total_column": True,
            "open_browser_on_click": True,
        }

    def setWebExports(self, _module: str, _pattern: str) -> None:
        pass


class Translation:
    def statistics_total(self) -> str:
        return "Total"


def load_entrypoint():
    aqt = types.ModuleType("aqt")
    aqt.gui_hooks = Hooks()
    aqt.mw = types.SimpleNamespace(addonManager=AddonManager(), col=None)
    aqt.dialogs = types.SimpleNamespace()

    deckbrowser = types.ModuleType("aqt.deckbrowser")
    deckbrowser.DeckBrowser = type("DeckBrowser", (), {})

    operations = types.ModuleType("aqt.operations")
    operations.QueryOp = type("QueryOp", (), {})

    utils = types.ModuleType("aqt.utils")
    utils.showWarning = lambda *args, **kwargs: None
    utils.tr = Translation()

    fake_modules = {
        "aqt": aqt,
        "aqt.deckbrowser": deckbrowser,
        "aqt.operations": operations,
        "aqt.utils": utils,
    }

    package_name = "deck_totals_entrypoint_test"
    spec = importlib.util.spec_from_file_location(
        package_name,
        ADDON / "__init__.py",
        submodule_search_locations=[str(ADDON)],
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    fake_modules[package_name] = module
    with patch.dict(sys.modules, fake_modules):
        spec.loader.exec_module(module)
    return module, aqt


class DeckTotalsEntrypointTests(unittest.TestCase):
    def test_import_registers_expected_hooks(self) -> None:
        _, aqt = load_entrypoint()
        self.assertEqual(len(aqt.gui_hooks.deck_browser_will_render_content), 1)
        self.assertEqual(len(aqt.gui_hooks.deck_browser_did_render), 1)
        self.assertEqual(len(aqt.gui_hooks.webview_will_set_content), 1)
        self.assertEqual(len(aqt.gui_hooks.webview_did_receive_js_message), 1)

    def test_loading_and_error_states_do_not_expose_stale_totals(self) -> None:
        module, _ = load_entrypoint()
        module._last_totals = {10: 42}
        module._browse_queries = {10: 'deck:"Example"'}

        loading = module._state("loading")
        failed = module._state("error", "boom")
        ready = module._state("ready")

        self.assertEqual(loading["totals"], {})
        self.assertEqual(loading["browsable"], [])
        self.assertFalse(loading["clickable"])
        self.assertEqual(failed["totals"], {})
        self.assertEqual(ready["totals"], {"10": 42})
        self.assertEqual(ready["browsable"], ["10"])
        self.assertTrue(ready["clickable"])


if __name__ == "__main__":
    unittest.main()
