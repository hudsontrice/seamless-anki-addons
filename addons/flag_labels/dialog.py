"""Tools menu dialog for naming each of Anki's seven flags."""

from __future__ import annotations

import sys
from collections.abc import Callable
from typing import Any

from aqt import mw
from aqt.qt import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)
from aqt.utils import disable_help_button, qconnect, restoreGeom, saveGeom

from .logic import (
    FLAG_INDEXES,
    MAX_LABEL_LENGTH,
    flag_title,
    normalize_labels,
    normalize_word,
    save_labels,
    shortcut_hint,
)

GEOMETRY_KEY = "simplyFlagLabels"
ADDON_MODULE = __package__ or __name__.split(".", 1)[0]
FLAG_HEX = {
    1: "#e57373",
    2: "#ffb74d",
    3: "#81c784",
    4: "#64b5f6",
    5: "#f48fb1",
    6: "#4dd0e1",
    7: "#ce93d8",
}

_dialog: FlagLabelsDialog | None = None


class FlagLabelsDialog(QDialog):
    silentlyClose = True

    def __init__(self, on_save: Callable[[dict[int, str], dict[int, str]], None]) -> None:
        super().__init__(mw)
        self._on_save = on_save
        self._edits: dict[int, QLineEdit] = {}
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setWindowTitle("Flag Labels")
        self.setMinimumWidth(420)
        disable_help_button(self)
        restoreGeom(self, GEOMETRY_KEY, default_size=(460, 380))
        mw.garbage_collect_on_dialog_finish(self)

        hint = QLabel(
            "These words appear to the left of the flag on the card screen. "
            "Leave a row blank to keep Anki’s icon only."
        )
        hint.setWordWrap(True)

        form = QFormLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(8)
        labels = normalize_labels(self._config().get("labels"))
        mac = sys.platform == "darwin"
        for index in FLAG_INDEXES:
            edit = QLineEdit()
            edit.setMaxLength(MAX_LABEL_LENGTH)
            edit.setPlaceholderText("Icon only")
            edit.setText(labels.get(index, ""))
            edit.setClearButtonEnabled(True)
            self._edits[index] = edit
            form.addRow(self._flag_label(index, mac), edit)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        qconnect(buttons.accepted, self.accept)
        qconnect(buttons.rejected, self.reject)

        layout = QVBoxLayout()
        layout.addWidget(hint)
        layout.addLayout(form)
        layout.addWidget(buttons)
        self.setLayout(layout)

    def _flag_label(self, index: int, mac: bool) -> QWidget:
        wrap = QWidget()
        row = QHBoxLayout(wrap)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        swatch = QLabel()
        swatch.setFixedSize(12, 12)
        swatch.setStyleSheet(
            f"background:{FLAG_HEX[index]}; border-radius:6px;"
            "border:1px solid rgba(0,0,0,0.28);"
        )
        swatch.setToolTip(flag_title(index))
        caption = QLabel(shortcut_hint(index, mac=mac))
        row.addWidget(swatch)
        row.addWidget(caption)
        return wrap

    def _config(self) -> dict[str, Any]:
        return mw.addonManager.getConfig(ADDON_MODULE) or {}

    def accept(self) -> None:
        old = normalize_labels(self._config().get("labels"))
        new = {
            index: normalize_word(self._edits[index].text())
            for index in FLAG_INDEXES
        }
        mw.addonManager.writeConfig(ADDON_MODULE, save_labels(self._config(), new))
        self._on_save(old, new)
        saveGeom(self, GEOMETRY_KEY)
        super().accept()

    def reject(self) -> None:
        saveGeom(self, GEOMETRY_KEY)
        super().reject()


def open_flag_labels_dialog(
    on_save: Callable[[dict[int, str], dict[int, str]], None],
) -> FlagLabelsDialog:
    global _dialog
    if _dialog is not None:
        _dialog.show()
        _dialog.raise_()
        _dialog.activateWindow()
        return _dialog
    _dialog = FlagLabelsDialog(on_save)
    qconnect(_dialog.finished, lambda *_args: _clear_dialog())
    _dialog.show()
    return _dialog


def close_flag_labels_dialog() -> None:
    dialog = _dialog
    if dialog is not None:
        dialog.reject()


def _clear_dialog() -> None:
    global _dialog
    _dialog = None
