"""Browse-aligned totals for Anki's deck list."""

from __future__ import annotations

import json
import logging
from typing import Any

from aqt import dialogs, gui_hooks, mw
from aqt.deckbrowser import DeckBrowser
from aqt.operations import QueryOp
from aqt.utils import showWarning, tr

from .logic import DeckSpec, TotalsResult, compute_totals

CMD_BROWSE = "seamlessDeckTotalsBrowse:"
LOGGER = logging.getLogger(__name__)

_browse_queries: dict[int, str] = {}
_last_totals: dict[int, int | None] = {}
_render_generation = 0


def _config() -> dict[str, Any]:
    return mw.addonManager.getConfig(__name__) or {}


def _translated_total() -> str:
    try:
        return tr.statistics_total()
    except Exception:
        return "Total"


def _labels() -> dict[str, str]:
    return {
        "total": _translated_total(),
        "description": (
            "Regular decks include cards temporarily in filtered decks. "
            "Filtered decks count cards matching their search."
        ),
        "loading": "Calculating deck total…",
        "unavailable": "This total could not be calculated.",
        "open": "Open {count} cards in Browse",
    }


def _snapshot_node(node: Any) -> DeckSpec:
    return DeckSpec(
        deck_id=int(node.deck_id),
        name=str(getattr(node, "name", "") or ""),
        filtered=bool(getattr(node, "filtered", False)),
        children=tuple(_snapshot_node(child) for child in (node.children or [])),
    )


def _tree_snapshot(deck_browser: DeckBrowser) -> tuple[DeckSpec, ...]:
    tree = deck_browser._render_data.tree
    return tuple(_snapshot_node(child) for child in (tree.children or []))


def _state(status: str, error: str | None = None) -> dict[str, Any]:
    config = _config()
    show_results = status in {"ready", "partial"}
    return {
        "status": status,
        "totals": (
            {str(did): count for did, count in _last_totals.items()}
            if show_results
            else {}
        ),
        "browsable": [str(did) for did in _browse_queries] if show_results else [],
        "clickable": bool(config.get("open_browser_on_click", True))
        and show_results,
        "labels": _labels(),
        "error": error,
    }


def _json_for_html(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "</", "<\\/"
    )


def _push_state(deck_browser: DeckBrowser, status: str, error: str | None = None) -> None:
    payload = json.dumps(
        _state(status, error), ensure_ascii=False, separators=(",", ":")
    )
    deck_browser.web.eval(
        f"window.SEAMLESS_DECK_TOTALS = {payload};"
        "if (window.seamlessDeckTotalsInject) {"
        "window.seamlessDeckTotalsInject();"
        "}"
    )


def _on_deck_browser_will_render_content(
    deck_browser: DeckBrowser, content: Any
) -> None:
    if not _config().get("show_total_column", True):
        return
    content.tree += (
        '\n<script type="application/json" id="seamless-deck-totals-data">'
        f"{_json_for_html(_state('loading'))}"
        "</script>\n"
    )


def _on_deck_browser_did_render(deck_browser: DeckBrowser) -> None:
    global _render_generation
    if mw.col is None or not _config().get("show_total_column", True):
        return

    _render_generation += 1
    generation = _render_generation
    roots = _tree_snapshot(deck_browser)
    _push_state(deck_browser, "loading")

    def success(result: TotalsResult) -> None:
        global _browse_queries, _last_totals
        if generation != _render_generation:
            return
        _last_totals = result.totals
        _browse_queries = result.browse_queries
        if result.errors:
            LOGGER.warning("Deck Totals partial failure: %s", "; ".join(result.errors))
        _push_state(deck_browser, "partial" if result.errors else "ready")

    def failure(error: Exception) -> None:
        if generation != _render_generation:
            return
        LOGGER.error(
            "Deck Totals calculation failed",
            exc_info=(type(error), error, error.__traceback__),
        )
        _push_state(deck_browser, "error", str(error))

    QueryOp(
        parent=mw,
        op=lambda col: compute_totals(col, roots),
        success=success,
    ).failure(failure).run_in_background()


def _on_webview_will_set_content(web_content: Any, context: Any) -> None:
    if not isinstance(context, DeckBrowser):
        return
    if not _config().get("show_total_column", True):
        return
    package = mw.addonManager.addonFromModule(__name__)
    web_content.css.append(f"/_addons/{package}/web/totals.css")
    web_content.js.append(f"/_addons/{package}/web/totals.js")


def _open_browser(query: str) -> None:
    try:
        browser = dialogs.open("Browser", mw)
        browser.activateWindow()
        search_for = getattr(browser, "search_for", None)
        if callable(search_for):
            search_for(query)
            return
        browser.form.searchEdit.lineEdit().setText(query)
        browser.onSearchActivated()
    except Exception as error:
        LOGGER.error(
            "Could not open Browse",
            exc_info=(type(error), error, error.__traceback__),
        )
        showWarning(f"Could not open Browse:\n{error}", parent=mw)


def _on_js_message(
    handled: tuple[bool, Any], message: str, context: Any
) -> tuple[bool, Any]:
    if not message.startswith(CMD_BROWSE):
        return handled
    if not isinstance(context, DeckBrowser):
        return (True, None)
    if not _config().get("open_browser_on_click", True):
        return (True, None)
    try:
        did = int(message[len(CMD_BROWSE) :])
    except ValueError:
        return (True, None)

    query = _browse_queries.get(did)
    if query:
        _open_browser(query)
    return (True, None)


mw.addonManager.setWebExports(__name__, r"web/.*(js|css)")
gui_hooks.deck_browser_will_render_content.append(_on_deck_browser_will_render_content)
gui_hooks.deck_browser_did_render.append(_on_deck_browser_did_render)
gui_hooks.webview_will_set_content.append(_on_webview_will_set_content)
gui_hooks.webview_did_receive_js_message.append(_on_js_message)
