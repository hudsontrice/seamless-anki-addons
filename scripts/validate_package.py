#!/usr/bin/env python3
"""Validate an Anki add-on archive before release."""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path, PurePosixPath

REQUIRED = {"__init__.py", "manifest.json", "config.json", "config.md", "README.md", "LICENSE"}
FORBIDDEN_PARTS = {"__pycache__", ".DS_Store", "meta.json"}
FORBIDDEN_SUFFIXES = {".pyc", ".pyo"}


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    if path.suffix != ".ankiaddon":
        errors.append("archive must end in .ankiaddon")
        return errors

    try:
        with zipfile.ZipFile(path) as archive:
            names = [PurePosixPath(name) for name in archive.namelist() if not name.endswith("/")]
            roots = {name.as_posix() for name in names}

            missing = REQUIRED - roots
            if missing:
                errors.append(f"missing root files: {', '.join(sorted(missing))}")

            for name in names:
                if any(part in FORBIDDEN_PARTS for part in name.parts):
                    errors.append(f"forbidden file: {name}")
                if name.suffix in FORBIDDEN_SUFFIXES:
                    errors.append(f"compiled Python file: {name}")

            for json_name in ("manifest.json", "config.json"):
                try:
                    json.loads(archive.read(json_name))
                except KeyError:
                    continue
                except (UnicodeDecodeError, json.JSONDecodeError) as error:
                    errors.append(f"invalid {json_name}: {error}")
    except (OSError, zipfile.BadZipFile) as error:
        errors.append(f"invalid archive: {error}")

    return errors


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {Path(sys.argv[0]).name} <file.ankiaddon>", file=sys.stderr)
        return 2

    path = Path(sys.argv[1])
    errors = validate(path)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    with zipfile.ZipFile(path) as archive:
        files = sum(not name.endswith("/") for name in archive.namelist())
    print(f"Validated {path} ({files} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
