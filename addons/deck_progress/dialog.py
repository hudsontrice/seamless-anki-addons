"""Native host dialog for Deck Progress."""

from __future__ import annotations

import json
import logging
from datetime import date
from typing import Any, Callable

from aqt import mw
from aqt.operations import QueryOp
from aqt.qt import (
    QApplication,
    QCalendarWidget,
    QDate,
    QDialog,
    QDialogButtonBox,
    QVBoxLayout,
)
from aqt.utils import (
    disable_help_button,
    qconnect,
    restoreGeom,
    saveGeom,
)
from aqt.webview import AnkiWebView

from .forecast import forecast_deck

LOGGER = logging.getLogger(__name__)
GEOMETRY_KEY = "simplyDeckProgress"
ADDON_MODULE = __package__ or __name__.split(".", 1)[0]
ASSET_VERSION = "10"
RANGE_KEYS = ("30", "60", "90", "180", "target")
RANGE_DAYS = {"30": 30, "60": 60, "90": 90, "180": 180}


class DeckProgressDialog(QDialog):
    silentlyClose = True

    def __init__(
        self,
        deck_id: int,
        on_close: Callable[[int], None] | None = None,
    ) -> None:
        super().__init__(mw)
        self.deck_id = deck_id
        self._forecast_today = date.today()
        self.range_key = self._saved_range_key()
        self.days = self._days_for_range(self.range_key)
        self._loaded_days = 0
        self._generation = 0
        self._on_close_callback = on_close
        self._closed = False
        self._setup_ui()
        self.show()
        self._load()

    def _setup_ui(self) -> None:
        self.setWindowTitle("Deck Progress")
        self.setMinimumSize(680, 520)
        disable_help_button(self)
        restoreGeom(self, GEOMETRY_KEY, default_size=(760, 620))
        mw.garbage_collect_on_dialog_finish(self)

        package = mw.addonManager.addonFromModule(ADDON_MODULE)
        base = f"/_addons/{package}/web"
        self.web = AnkiWebView(self)
        self.web.set_bridge_command(self._on_bridge_command, self)
        self.web.stdHtml(
            """
            <main id="deck-progress" aria-live="polite">
              <div class="deck-progress-loading" role="status">
                Calculating forecast…
              </div>
            </main>
            """,
            css=[f"{base}/simulate.css?v={ASSET_VERSION}"],
            js=[f"{base}/simulate.js?v={ASSET_VERSION}"],
            context=self,
        )

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        qconnect(buttons.rejected, self.reject)
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.web, 1)
        layout.addWidget(buttons)
        buttons.setContentsMargins(12, 0, 12, 12)
        self.setLayout(layout)

    def _config(self) -> dict[str, Any]:
        return mw.addonManager.getConfig(ADDON_MODULE) or {}

    def _target(self) -> str | None:
        value = self._config().get("target_dates", {}).get(str(self.deck_id))
        try:
            return date.fromisoformat(str(value)).isoformat() if value else None
        except ValueError:
            return None

    def _include_suspended(self) -> bool:
        return bool(self._config().get("include_suspended", False))

    def _saved_range_key(self) -> str:
        key = str(self._config().get("range_key") or "30")
        if key not in RANGE_KEYS:
            return "30"
        if key == "target" and not self._target():
            return "30"
        return key

    def _days_for_range(self, key: str) -> int:
        if key == "target":
            target = self._target()
            if not target:
                return 30
            days = (date.fromisoformat(target) - self._forecast_today).days + 1
            return max(1, min(730, days))
        return RANGE_DAYS.get(key, 30)

    def _save_range_key(self, key: str) -> None:
        if key not in RANGE_KEYS:
            return
        config = self._config()
        config["range_key"] = key
        mw.addonManager.writeConfig(ADDON_MODULE, config)

    def _save_target(self, value: str | None) -> None:
        config = self._config()
        targets = dict(config.get("target_dates", {}))
        if value:
            targets[str(self.deck_id)] = date.fromisoformat(value).isoformat()
        else:
            targets.pop(str(self.deck_id), None)
        config["target_dates"] = targets
        mw.addonManager.writeConfig(ADDON_MODULE, config)

    def _choose_target(self) -> None:
        picker = QDialog(self)
        picker.setWindowTitle("Choose Target Date")
        disable_help_button(picker)

        calendar = QCalendarWidget(picker)
        minimum = self._forecast_today
        calendar.setMinimumDate(QDate(minimum.year, minimum.month, minimum.day))
        current = self._target()
        if current:
            selected = date.fromisoformat(current)
            calendar.setSelectedDate(
                QDate(selected.year, selected.month, selected.day)
            )

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        qconnect(buttons.accepted, picker.accept)
        qconnect(buttons.rejected, picker.reject)

        layout = QVBoxLayout(picker)
        layout.addWidget(calendar)
        layout.addWidget(buttons)
        if not picker.exec():
            return

        selected = calendar.selectedDate()
        value = date(
            selected.year(), selected.month(), selected.day()
        ).isoformat()
        self._save_target(value)
        self.web.eval(
            "if (window.simplyDeckProgressUpdateTarget) {"
            f"window.simplyDeckProgressUpdateTarget({json.dumps(value)});"
            "}"
        )

    def _push(self, state: dict[str, Any]) -> None:
        if self._closed:
            return
        state["target_date"] = self._target()
        state["rangeKey"] = self.range_key
        payload = json.dumps(
            state, ensure_ascii=False, separators=(",", ":")
        ).replace("</", "<\\/")
        self.web.eval(
            f"window.SIMPLY_DECK_PROGRESS = {payload};"
            "if (window.simplyDeckProgressRender) {"
            "window.simplyDeckProgressRender();"
            "}"
        )

    def _load(
        self,
        horizon: int | None = None,
        show_loading: bool = True,
    ) -> None:
        if mw.col is None:
            return
        horizon = max(90, int(horizon or self.days))
        self._generation += 1
        generation = self._generation
        if show_loading:
            self._push({"status": "loading", "days": self.days})

        def success(result: dict[str, Any]) -> None:
            if generation != self._generation or self._closed:
                return
            result["status"] = "ready"
            self._forecast_today = date.fromisoformat(result["today"])
            result["days"] = self.days
            self._loaded_days = horizon
            result["available_days"] = horizon
            result["summary"] = result.get("summary_by_range", {}).get(
                str(self.days), result["summary"]
            )
            self._push(result)

        def failure(error: Exception) -> None:
            if generation != self._generation or self._closed:
                return
            LOGGER.error(
                "Deck Progress forecast failed",
                exc_info=(type(error), error, error.__traceback__),
            )
            self._push(
                {
                    "status": "error",
                    "days": self.days,
                    "error": str(error),
                }
            )

        QueryOp(
            parent=self,
            op=lambda col: forecast_deck(
                col,
                self.deck_id,
                horizon,
                include_suspended=self._include_suspended(),
            ),
            success=success,
        ).failure(failure).run_in_background()

    def _on_bridge_command(self, command: str) -> Any:
        if command == "close":
            self.reject()
            return None
        if command == "options":
            self._open_deck_options()
            return None
        if command == "choose_target":
            self._choose_target()
            return None
        if command.startswith("range:"):
            key = command.split(":", 1)[1]
            if key not in RANGE_KEYS:
                return None
            self._save_range_key(key)
            self.range_key = (
                "30" if key == "target" and not self._target() else key
            )
            self.days = self._days_for_range(self.range_key)
            if self.days > self._loaded_days:
                self._load(self.days, show_loading=False)
            return None
        if command.startswith("target:"):
            raw = command.split(":", 1)[1]
            try:
                value = date.fromisoformat(raw).isoformat() if raw else None
            except ValueError:
                return None
            self._save_target(value)
            self.web.eval(
                "if (window.simplyDeckProgressUpdateTarget) {"
                f"window.simplyDeckProgressUpdateTarget({json.dumps(value)});"
                "}"
            )
            return None
        if command.startswith("suspended:"):
            config = self._config()
            config["include_suspended"] = (
                command.split(":", 1)[1] == "1"
            )
            mw.addonManager.writeConfig(ADDON_MODULE, config)
            self._load(max(90, self._loaded_days, self.days))
        return None

    def _open_deck_options(self) -> None:
        from anki.decks import DeckId
        from aqt.deckoptions import display_options_for_deck_id

        if mw.col is None:
            return
        display_options_for_deck_id(DeckId(self.deck_id))
        options = QApplication.activeModalWidget()
        if options is not None and options is not self:
            qconnect(options.finished, self._on_options_closed)

    def _on_options_closed(self, *_args: Any) -> None:
        if self._closed or mw.col is None:
            return
        self.show()
        self.raise_()
        self.activateWindow()
        self._load(max(90, self._loaded_days, self.days), show_loading=False)

    def reject(self) -> None:
        if self._closed:
            return
        self._closed = True
        saveGeom(self, GEOMETRY_KEY)
        self.web.cleanup()
        if self._on_close_callback:
            self._on_close_callback(self.deck_id)
        super().reject()
