"""Quick Rebuild controls for filtered decks in Anki's deck list."""

from __future__ import annotations

import json
import logging
from typing import Any

from anki.decks import DeckId
from aqt import gui_hooks, mw
from aqt.deckbrowser import DeckBrowser
from aqt.operations.scheduling import rebuild_filtered_deck
from aqt.qt import QAction, QMenu
from aqt.utils import qconnect, showWarning, tooltip, tr

CMD_REBUILD = "seamlessFilteredDeckRebuild:"
LOGGER = logging.getLogger(__name__)
_last_ids: list[int] = []


def _config() -> dict[str, Any]:
    return mw.addonManager.getConfig(__name__) or {}


def _is_filtered_deck(deck: Any) -> bool:
    if not deck:
        return False
    if isinstance(deck, dict):
        return bool(deck.get("dyn"))
    return bool(getattr(deck, "is_filtered", lambda: False)())


def _filtered_deck_ids(col) -> list[int]:
    ids: list[int] = []
    for deck in col.decks.all():
        if _is_filtered_deck(deck):
            try:
                ids.append(int(deck["id"] if isinstance(deck, dict) else deck.id))
            except (KeyError, TypeError, ValueError):
                LOGGER.warning("Ignored filtered deck with an invalid ID")
                continue
    return ids


def _rebuild_label() -> str:
    try:
        return tr.actions_rebuild()
    except Exception:
        return "Rebuild"


def _rebuild(did: int) -> None:
    if mw.col is None:
        return
    deck = mw.col.decks.get(did)
    if not _is_filtered_deck(deck):
        showWarning("This deck is not a filtered deck.", parent=mw)
        return

    label = _rebuild_label()

    def success(output: Any) -> None:
        tooltip(f"{label}: {int(output.count):,}", parent=mw)

    def failure(error: Exception) -> None:
        LOGGER.error(
            "Filtered deck rebuild failed",
            exc_info=(type(error), error, error.__traceback__),
        )
        showWarning(f"{label} failed:\n{error}", parent=mw)

    rebuild_filtered_deck(parent=mw, deck_id=DeckId(did)).success(success).failure(
        failure
    ).run_in_background()


def _payload() -> dict[str, Any]:
    label = _rebuild_label()
    return {
        "ids": _last_ids,
        "labels": {
            "rebuild": label,
        },
    }


def _json_for_html(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "</", "<\\/"
    )


def _on_deck_browser_will_render_content(
    deck_browser: DeckBrowser, content: Any
) -> None:
    global _last_ids
    if mw.col is None or not _config().get("show_hover_icon", True):
        return
    try:
        _last_ids = _filtered_deck_ids(mw.col)
    except Exception as error:
        LOGGER.error(
            "Could not list filtered decks",
            exc_info=(type(error), error, error.__traceback__),
        )
        _last_ids = []
    content.tree += (
        '\n<script type="application/json" id="seamless-filtered-deck-data">'
        f"{_json_for_html(_payload())}"
        "</script>\n"
    )


def _on_deck_browser_did_render(deck_browser: DeckBrowser) -> None:
    if not _config().get("show_hover_icon", True):
        return
    payload = json.dumps(_payload(), ensure_ascii=False, separators=(",", ":"))
    deck_browser.web.eval(
        f"window.SEAMLESS_FILTERED_DECK_REBUILD = {payload};"
        "if (window.seamlessFilteredDeckRebuildInject) {"
        "window.seamlessFilteredDeckRebuildInject();"
        "}"
    )


def _on_webview_will_set_content(web_content: Any, context: Any) -> None:
    if not isinstance(context, DeckBrowser):
        return
    if not _config().get("show_hover_icon", True):
        return
    package = mw.addonManager.addonFromModule(__name__)
    web_content.css.append(f"/_addons/{package}/web/rebuild.css")
    web_content.js.append(f"/_addons/{package}/web/rebuild.js")


def _on_js_message(
    handled: tuple[bool, Any], message: str, context: Any
) -> tuple[bool, Any]:
    if not message.startswith(CMD_REBUILD):
        return handled
    if not isinstance(context, DeckBrowser):
        return (True, None)
    try:
        did = int(message[len(CMD_REBUILD) :])
    except ValueError:
        return (True, None)
    _rebuild(did)
    return (True, None)


def _on_options_menu(menu: QMenu, did: int) -> None:
    if not _config().get("add_gear_menu_item", True) or mw.col is None:
        return
    deck = mw.col.decks.get(did)
    if not _is_filtered_deck(deck):
        return
    action = QAction(_rebuild_label(), menu)
    qconnect(action.triggered, lambda _checked=False, deck_id=did: _rebuild(deck_id))
    existing = menu.actions()
    if existing:
        menu.insertAction(existing[0], action)
    else:
        menu.addAction(action)


mw.addonManager.setWebExports(__name__, r"web/.*(js|css)")
gui_hooks.deck_browser_will_render_content.append(_on_deck_browser_will_render_content)
gui_hooks.deck_browser_did_render.append(_on_deck_browser_did_render)
gui_hooks.webview_will_set_content.append(_on_webview_will_set_content)
gui_hooks.webview_did_receive_js_message.append(_on_js_message)
gui_hooks.deck_browser_will_show_options_menu.append(_on_options_menu)
