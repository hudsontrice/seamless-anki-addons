"""Show named words beside Anki's reviewer flag icon."""

from __future__ import annotations

import json
import logging
from typing import Any

from aqt import gui_hooks, mw
from aqt.qt import QAction
from aqt.utils import qconnect

from .logic import (
    DEFAULT_LABELS,
    anki_renames,
    cleared_flags,
    is_card_screen,
    normalize_labels,
    reviewer_state,
)

LOGGER = logging.getLogger(__name__)
MENU_TEXT = "Flag Labels..."


def _config() -> dict[str, Any]:
    return mw.addonManager.getConfig(__name__) or {}


def _labels() -> dict[int, str]:
    config = _config()
    raw = config.get("labels")
    defaults = DEFAULT_LABELS if not isinstance(raw, dict) or not raw else None
    return normalize_labels(raw, defaults)


def _state() -> dict[str, Any]:
    return reviewer_state(_labels())


def _json_for_html(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "</", "<\\/"
    )


def _on_webview_will_set_content(web_content: Any, context: Any) -> None:
    if not is_card_screen(context):
        return
    package = mw.addonManager.addonFromModule(__name__)
    web_content.css.append(f"/_addons/{package}/web/labels.css")
    web_content.js.append(f"/_addons/{package}/web/labels.js")
    web_content.head += (
        '<script type="application/json" id="simply-flag-labels-data">'
        f"{_json_for_html(_state())}"
        "</script>\n"
    )


def _push_reviewer_labels(card: Any) -> None:
    reviewer = getattr(mw, "reviewer", None)
    web = getattr(reviewer, "web", None) if reviewer is not None else None
    if web is None:
        return
    try:
        flag = int(card.user_flag()) if card is not None else 0
    except Exception:
        flag = 0
    payload = json.dumps(_state(), ensure_ascii=False, separators=(",", ":"))
    web.eval(
        f"window.SIMPLY_FLAG_LABELS={payload};"
        "if(window.simplyFlagLabelsDraw){"
        f"window.simplyFlagLabelsDraw({flag});"
        "}"
    )


def _current_anki_labels() -> dict[int, str]:
    flags = getattr(mw, "flags", None)
    if flags is None:
        return {}
    current: dict[int, str] = {}
    try:
        for flag in flags.all():
            current[int(flag.index)] = str(flag.label or "")
    except Exception:
        LOGGER.debug("Could not read Anki flag names", exc_info=True)
    return current


def _sync_anki_flag_names(
    old: dict[int, str] | None = None,
    new: dict[int, str] | None = None,
) -> None:
    if mw.col is None or not _config().get("sync_anki_flag_names", True):
        return
    flags = getattr(mw, "flags", None)
    if flags is None:
        return
    labels = new if new is not None else _labels()
    rename = getattr(flags, "rename_flag", None)
    restore = getattr(flags, "restore_default_flag_name", None)
    if callable(rename):
        for index, word in anki_renames(labels, _current_anki_labels()):
            try:
                rename(index, word)
            except Exception:
                LOGGER.warning(
                    "Could not rename flag %s to %r", index, word, exc_info=True
                )
    if old is not None and callable(restore):
        for index in cleared_flags(old, labels):
            try:
                restore(index)
            except Exception:
                LOGGER.warning("Could not restore flag %s", index, exc_info=True)


def _after_labels_saved(old: dict[int, str], new: dict[int, str]) -> None:
    _sync_anki_flag_names(old, new)
    reviewer = getattr(mw, "reviewer", None)
    card = getattr(reviewer, "card", None) if reviewer is not None else None
    _push_reviewer_labels(card)


def _open_dialog() -> None:
    from .dialog import open_flag_labels_dialog

    open_flag_labels_dialog(_after_labels_saved)


def _on_config() -> bool:
    _open_dialog()
    return True


def _setup_menu() -> None:
    form = getattr(mw, "form", None)
    menu = getattr(form, "menuTools", None) if form is not None else None
    if menu is None:
        return
    action = QAction(MENU_TEXT, mw)
    qconnect(action.triggered, lambda *_args: _open_dialog())
    menu.addAction(action)


def _on_profile_will_close() -> None:
    from .dialog import close_flag_labels_dialog

    close_flag_labels_dialog()


def _on_reviewer_did_show_question(card: Any) -> None:
    _push_reviewer_labels(card)


mw.addonManager.setWebExports(__name__, r"web/.*(js|css)")
mw.addonManager.setConfigAction(__name__, _on_config)
_setup_menu()
gui_hooks.webview_will_set_content.append(_on_webview_will_set_content)
gui_hooks.reviewer_did_show_question.append(_on_reviewer_did_show_question)
gui_hooks.profile_will_close.append(_on_profile_will_close)
