"""Normalize flag words and keep them aligned with Anki's 1–7 flags."""

from __future__ import annotations

from typing import Any, Mapping

FLAG_INDEXES = (1, 2, 3, 4, 5, 6, 7)
MAX_LABEL_LENGTH = 40
FLAG_COLORS = {
    1: "red",
    2: "orange",
    3: "green",
    4: "blue",
    5: "pink",
    6: "turquoise",
    7: "purple",
}
DEFAULT_LABELS = {
    2: "must learn",
    7: "needs correction",
}
CARD_SCREEN_TYPES = frozenset({"Reviewer", "Previewer", "CardLayout"})


def _as_flag_index(key: Any) -> int | None:
    try:
        index = int(key)
    except (TypeError, ValueError):
        return None
    if index not in FLAG_INDEXES:
        return None
    return index


def normalize_word(value: Any) -> str:
    word = " ".join(str(value or "").split())
    if len(word) > MAX_LABEL_LENGTH:
        return word[:MAX_LABEL_LENGTH].rstrip()
    return word


def normalize_labels(raw: Any, defaults: Mapping[int, str] | None = None) -> dict[int, str]:
    """Return flag index → word. Empty words stay in the map as \"\"."""
    fallback = dict(defaults) if defaults is not None else {}
    labels = {index: normalize_word(fallback.get(index, "")) for index in FLAG_INDEXES}
    if not isinstance(raw, dict):
        return labels
    for key, value in raw.items():
        index = _as_flag_index(key)
        if index is None:
            continue
        labels[index] = normalize_word(value)
    return labels


def visible_labels(labels: Mapping[int, str]) -> dict[str, str]:
    return {str(index): word for index, word in labels.items() if word}


def label_for_flag(labels: Mapping[int, str], flag: int) -> str:
    if flag not in FLAG_INDEXES:
        return ""
    return labels.get(flag, "")


def search_query(flag: int) -> str:
    if flag not in FLAG_INDEXES:
        return ""
    return f"flag:{flag}"


def reviewer_state(labels: Mapping[int, str]) -> dict[str, Any]:
    visible = visible_labels(labels)
    queries = {
        str(index): search_query(index)
        for index, word in labels.items()
        if word
    }
    return {"labels": visible, "queries": queries}


def flag_title(index: int) -> str:
    return FLAG_COLORS.get(index, "").capitalize()


def shortcut_hint(index: int, *, mac: bool) -> str:
    if index not in FLAG_INDEXES:
        return ""
    key = f"⌘{index}" if mac else f"Ctrl+{index}"
    return f"{flag_title(index)} ({key})"


def labels_config(labels: Mapping[int, str]) -> dict[str, str]:
    return {str(index): labels.get(index, "") for index in FLAG_INDEXES}


def save_labels(config: Mapping[str, Any], labels: Mapping[int, str]) -> dict[str, Any]:
    out = dict(config)
    out["labels"] = labels_config(labels)
    return out


def anki_renames(
    labels: Mapping[int, str], current: Mapping[int, str]
) -> tuple[tuple[int, str], ...]:
    """Flag indexes whose Anki names should be rewritten to match addon words."""
    changes: list[tuple[int, str]] = []
    for index, word in labels.items():
        if not word:
            continue
        if current.get(index, "") != word:
            changes.append((index, word))
    return tuple(changes)


def cleared_flags(
    old: Mapping[int, str], new: Mapping[int, str]
) -> tuple[int, ...]:
    """Flags that had a word and were cleared in this save."""
    return tuple(
        index
        for index in FLAG_INDEXES
        if old.get(index) and not new.get(index)
    )


def is_card_screen(context: Any) -> bool:
    return type(context).__name__ in CARD_SCREEN_TYPES
