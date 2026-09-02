"""Review Calendar — Simply Anki: native GitHub-style review calendar."""

from __future__ import annotations

import json
import logging
from typing import Any

from pathlib import Path

from aqt import dialogs, gui_hooks, mw
from aqt.deckbrowser import DeckBrowser
from aqt.operations import QueryOp
from aqt.overview import Overview
from aqt.utils import showWarning

from .activity import build_calendar, report_to_state
from .logic import offset_for_iso, today_iso_for_cutoff

LOGGER = logging.getLogger(__name__)
CMD_BROWSE = "simplyReviewCalendarBrowse:"
CMD_WEEK = "simplyReviewCalendarWeek:"
CMD_LOAD = "simplyReviewCalendarLoad:"
CMD_CONFIG = "simplyReviewCalendarConfig:"
ASSET_VERSION = "23"
BOOL_KEYS = {
    "show_stats",
    "show_months",
    "show_weekdays",
    "alternate_months",
    "show_simulate_target",
}
RANGE_MODES = {"rolling", "year"}
COLOR_THEMES = {"blue", "green", "teal", "orange", "rose", "purple"}
DECK_PROGRESS_MODULE = "deck_progress"
# Cap how far a Simulate target can stretch the calendar forward.
MAX_TARGET_EXTEND_DAYS = 730

_render_generation = 0
_last_state: dict[str, Any] = {"status": "loading"}


def _config() -> dict[str, Any]:
    return mw.addonManager.getConfig(__name__) or {}


def _json_for_html(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "</", "<\\/"
    )


def _range_mode(config: dict[str, Any] | None = None) -> str:
    config = config or _config()
    mode = str(config.get("range_mode", "rolling")).strip().lower()
    return mode if mode in RANGE_MODES else "rolling"


def _color_theme(config: dict[str, Any] | None = None) -> str:
    config = config or _config()
    theme = str(config.get("color_theme", "blue")).strip().lower()
    return theme if theme in COLOR_THEMES else "blue"


def _due_theme(config: dict[str, Any] | None = None) -> str:
    config = config or _config()
    theme = str(config.get("due_theme", "orange")).strip().lower()
    return theme if theme in COLOR_THEMES else "orange"


def _deck_progress_config() -> dict[str, Any]:
    """Load Deck Progress user config (targets live in meta.json)."""
    try:
        cfg = mw.addonManager.getConfig(DECK_PROGRESS_MODULE)
        if isinstance(cfg, dict) and cfg.get("target_dates"):
            return cfg
        if isinstance(cfg, dict):
            # May be defaults only — fall through to meta.json.
            merged = dict(cfg)
        else:
            merged = {}
    except Exception:
        merged = {}

    try:
        meta_path = Path(mw.addonManager.addonsFolder()) / DECK_PROGRESS_MODULE / "meta.json"
        if meta_path.is_file():
            raw = json.loads(meta_path.read_text(encoding="utf-8"))
            user = raw.get("config") if isinstance(raw, dict) else None
            if isinstance(user, dict):
                merged.update(user)
    except Exception:
        LOGGER.debug("Could not read Deck Progress meta.json", exc_info=True)
    return merged


def _parse_iso_date(value: Any) -> str | None:
    if not value:
        return None
    try:
        from datetime import date as _date

        return _date.fromisoformat(str(value)).isoformat()
    except ValueError:
        return None


def _simulate_target_dates() -> list[str]:
    """Return Simulate target dates to mark on the calendar.

    Prefers the current deck's target; if none, includes all saved targets so
    the marker still appears on the deck browser.
    """
    if mw.col is None:
        return []
    progress_config = _deck_progress_config()
    targets = progress_config.get("target_dates") or {}
    if not isinstance(targets, dict) or not targets:
        return []

    parsed: list[str] = []
    try:
        deck_id = str(mw.col.decks.get_current_id())
    except Exception:
        deck_id = ""

    current = _parse_iso_date(targets.get(deck_id))
    if current:
        return [current]

    for value in targets.values():
        iso = _parse_iso_date(value)
        if iso and iso not in parsed:
            parsed.append(iso)
    return sorted(parsed)


def _display_options(config: dict[str, Any] | None = None) -> dict[str, Any]:
    config = config or _config()
    return {
        "show_stats": bool(config.get("show_stats", False)),
        "show_months": bool(config.get("show_months", False)),
        "show_weekdays": bool(config.get("show_weekdays", False)),
        "alternate_months": bool(config.get("alternate_months", False)),
        "show_simulate_target": bool(config.get("show_simulate_target", False)),
        "range_mode": _range_mode(config),
        "color_theme": _color_theme(config),
        "due_theme": _due_theme(config),
        "open_browser_on_click": bool(config.get("open_browser_on_click", True)),
        "week_start": int(config.get("week_start", 1)),
    }


def _options(current_deck_only: bool) -> dict[str, Any]:
    config = _config()
    options = _display_options(config)
    options.update(
        {
            "history_days": int(config.get("history_days", 365)),
            "forecast_days": int(config.get("forecast_days", 30)),
            "exclude_reschedules": bool(config.get("exclude_reschedules", True)),
            "current_deck_only": current_deck_only,
        }
    )
    return options


def _shell_html(view: str) -> str:
    # Reuse last ready snapshot so refresh doesn't blank the calendar.
    bootstrap = (
        dict(_last_state)
        if _last_state.get("status") == "ready"
        else {"status": "loading", **_display_options()}
    )
    bootstrap.update(_display_options())
    return (
        f'\n<div id="simply-review-calendar" data-view="{view}" '
        'aria-live="polite">'
        '<div class="simply-rc-loading">Loading calendar…</div>'
        "</div>\n"
        '<script type="application/json" id="simply-review-calendar-data">'
        f"{_json_for_html(bootstrap)}"
        "</script>\n"
    )


def _push(web: Any, state: dict[str, Any]) -> None:
    global _last_state
    _last_state = state
    payload = json.dumps(state, ensure_ascii=False, separators=(",", ":"))
    web.eval(
        f"window.SIMPLY_REVIEW_CALENDAR = {payload};"
        "if (window.simplyReviewCalendarRender) {"
        "window.simplyReviewCalendarRender();"
        "}"
    )


def _load(web: Any, *, current_deck_only: bool) -> None:
    global _render_generation
    if mw.col is None or not _config().get("show_on_deck_browser", True):
        return
    if current_deck_only and not _config().get("show_on_overview", True):
        return

    _render_generation += 1
    generation = _render_generation
    options = _options(current_deck_only)
    show_target = bool(options.get("show_simulate_target"))
    target_dates = _simulate_target_dates() if show_target else []
    extend_to: int | None = None
    if target_dates:
        try:
            day_cutoff = int(mw.col.sched.day_cutoff)
            today_iso = today_iso_for_cutoff(day_cutoff)
            future_offsets = [
                offset_for_iso(today_iso, iso)
                for iso in target_dates
                if 0 <= offset_for_iso(today_iso, iso) <= MAX_TARGET_EXTEND_DAYS
            ]
            if future_offsets:
                extend_to = max(future_offsets)
        except Exception:
            LOGGER.debug("Could not extend calendar to Simulate target", exc_info=True)

    def success(result: dict[str, Any]) -> None:
        if generation != _render_generation:
            return
        result.update(_display_options())
        if target_dates:
            result["simulate_targets"] = target_dates
            result["simulate_target"] = target_dates[0]
        _push(web, result)

    def failure(error: Exception) -> None:
        if generation != _render_generation:
            return
        LOGGER.error(
            "Review Calendar failed",
            exc_info=(type(error), error, error.__traceback__),
        )
        _push(
            web,
            {
                "status": "error",
                "error": str(error),
                **_display_options(),
            },
        )

    QueryOp(
        parent=mw,
        op=lambda col: report_to_state(
            build_calendar(
                col,
                history_days=options["history_days"],
                forecast_days=options["forecast_days"],
                week_start=options["week_start"],
                exclude_reschedules=options["exclude_reschedules"],
                current_deck_only=current_deck_only,
                range_mode=options["range_mode"],
                extend_to_offset=extend_to,
            ),
            simulate_targets=target_dates,
        ),
        success=success,
    ).failure(failure).run_in_background()


def _on_deck_browser_will_render_content(
    deck_browser: DeckBrowser, content: Any
) -> None:
    if not _config().get("show_on_deck_browser", True):
        return
    content.stats += _shell_html("deckbrowser")


def _on_deck_browser_did_render(deck_browser: DeckBrowser) -> None:
    _load(deck_browser.web, current_deck_only=False)


def _on_overview_will_render_content(overview: Overview, content: Any) -> None:
    if not _config().get("show_on_overview", True):
        return
    content.table += _shell_html("overview")


def _on_overview_did_refresh(overview: Overview) -> None:
    _load(overview.web, current_deck_only=True)


def _on_webview_will_set_content(web_content: Any, context: Any) -> None:
    if not isinstance(context, (DeckBrowser, Overview)):
        return
    config = _config()
    if isinstance(context, DeckBrowser) and not config.get(
        "show_on_deck_browser", True
    ):
        return
    if isinstance(context, Overview) and not config.get("show_on_overview", True):
        return
    package = mw.addonManager.addonFromModule(__name__)
    base = f"/_addons/{package}/web"
    web_content.css.append(f"{base}/calendar.css?v={ASSET_VERSION}")
    web_content.js.append(f"{base}/calendar.js?v={ASSET_VERSION}")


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


def _save_week_start(value: int) -> None:
    config = _config()
    config["week_start"] = int(value) % 7
    mw.addonManager.writeConfig(__name__, config)


def _save_config_value(key: str, value: str) -> bool:
    """Persist a settings-menu change. Returns True if a data reload is needed."""
    config = _config()
    if key in BOOL_KEYS:
        config[key] = value in {"1", "true", "True"}
        mw.addonManager.writeConfig(__name__, config)
        return key == "show_simulate_target"
    if key == "range_mode":
        mode = value.strip().lower()
        if mode not in RANGE_MODES:
            return False
        config["range_mode"] = mode
        mw.addonManager.writeConfig(__name__, config)
        return True
    if key in {"color_theme", "due_theme"}:
        theme = value.strip().lower()
        if theme not in COLOR_THEMES:
            return False
        config[key] = theme
        mw.addonManager.writeConfig(__name__, config)
        return False
    return False


def _on_js_message(
    handled: tuple[bool, Any], message: str, context: Any
) -> tuple[bool, Any]:
    if message.startswith(CMD_LOAD):
        web = getattr(context, "web", None)
        if web is None:
            return (True, None)
        view = message[len(CMD_LOAD) :]
        _load(web, current_deck_only=view == "overview")
        return (True, None)

    if message.startswith(CMD_CONFIG):
        raw = message[len(CMD_CONFIG) :]
        if "=" not in raw:
            return (True, None)
        key, value = raw.split("=", 1)
        needs_reload = _save_config_value(key, value)
        if needs_reload:
            web = getattr(context, "web", None)
            if web is not None:
                current_deck_only = isinstance(context, Overview)
                _load(web, current_deck_only=current_deck_only)
        return (True, None)

    if message.startswith(CMD_WEEK):
        try:
            value = int(message[len(CMD_WEEK) :])
        except ValueError:
            return (True, None)
        _save_week_start(value)
        web = getattr(context, "web", None)
        if web is not None:
            current_deck_only = isinstance(context, Overview)
            _load(web, current_deck_only=current_deck_only)
        return (True, None)

    if not message.startswith(CMD_BROWSE):
        return handled
    if not _config().get("open_browser_on_click", True):
        return (True, None)
    try:
        offset = int(message[len(CMD_BROWSE) :])
    except ValueError:
        return (True, None)
    _open_browser(f"prop:rated={offset}")
    return (True, None)


mw.addonManager.setWebExports(__name__, r"web/.*(js|css)")
gui_hooks.deck_browser_will_render_content.append(_on_deck_browser_will_render_content)
gui_hooks.deck_browser_did_render.append(_on_deck_browser_did_render)
gui_hooks.overview_will_render_content.append(_on_overview_will_render_content)
try:
    gui_hooks.overview_did_refresh.append(_on_overview_did_refresh)
except AttributeError:
    pass
gui_hooks.webview_will_set_content.append(_on_webview_will_set_content)
gui_hooks.webview_did_receive_js_message.append(_on_js_message)
