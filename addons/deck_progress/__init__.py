"""Compact deck progress and workload forecasts for Anki."""

from __future__ import annotations

import logging
from typing import Any

from aqt import gui_hooks, mw
from aqt.qt import QAction, QMenu
from aqt.utils import qconnect, showWarning, tr

LOGGER = logging.getLogger(__name__)
_dialogs: dict[int, Any] = {}


def _config() -> dict[str, Any]:
    return mw.addonManager.getConfig(__name__) or {}


def _is_filtered(deck: Any) -> bool:
    if not deck:
        return False
    if isinstance(deck, dict):
        return bool(deck.get("dyn"))
    return bool(getattr(deck, "is_filtered", lambda: False)())


def _action_text(action: Any) -> str:
    text = getattr(action, "text", "")
    if callable(text):
        text = text()
    return str(text or "").replace("&", "").strip().lower()


def _options_labels() -> set[str]:
    labels = {"options"}
    try:
        labels.add(tr.actions_options().replace("&", "").strip().lower())
    except Exception:
        pass
    return labels


def _insert_after_options(menu: QMenu, action: QAction) -> None:
    existing = menu.actions()
    labels = _options_labels()
    insert_before = None
    found = False
    for item in existing:
        if found:
            insert_before = item
            break
        if _action_text(item) in labels:
            found = True
    if not found and len(existing) >= 2:
        insert_before = existing[2] if len(existing) > 2 else None
    if insert_before is not None:
        menu.insertAction(insert_before, action)
    else:
        menu.addAction(action)


def _dialog_closed(deck_id: int) -> None:
    _dialogs.pop(deck_id, None)


def _simulate(deck_id: int) -> None:
    if mw.col is None:
        return
    deck = mw.col.decks.get(deck_id)
    if not deck or _is_filtered(deck):
        showWarning("Simulate is available for regular decks only.", parent=mw)
        return

    existing = _dialogs.get(deck_id)
    if existing is not None:
        existing.show()
        existing.raise_()
        existing.activateWindow()
        return

    try:
        from .dialog import DeckProgressDialog

        _dialogs[deck_id] = DeckProgressDialog(deck_id, _dialog_closed)
    except Exception as error:
        LOGGER.error(
            "Could not open Deck Progress",
            exc_info=(type(error), error, error.__traceback__),
        )
        showWarning(f"Could not open Deck Progress:\n{error}", parent=mw)


def _on_options_menu(menu: QMenu, deck_id: int) -> None:
    if mw.col is None or not _config().get("show_menu_item", True):
        return
    deck = mw.col.decks.get(deck_id)
    if not deck or _is_filtered(deck):
        return

    action = QAction("Simulate", menu)
    qconnect(
        action.triggered,
        lambda _checked=False, did=deck_id: _simulate(did),
    )
    _insert_after_options(menu, action)


def _on_profile_will_close() -> None:
    for dialog in list(_dialogs.values()):
        dialog.reject()
    _dialogs.clear()


mw.addonManager.setWebExports(__name__, r"web/.*(js|css)")
gui_hooks.deck_browser_will_show_options_menu.append(_on_options_menu)
gui_hooks.profile_will_close.append(_on_profile_will_close)
