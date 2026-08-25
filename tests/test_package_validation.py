from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "validate_package.py"
SPEC = importlib.util.spec_from_file_location("validate_package", MODULE_PATH)
assert SPEC and SPEC.loader
validator = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = validator
SPEC.loader.exec_module(validator)


class PackageValidationTests(unittest.TestCase):
    def make_archive(self, files: dict[str, str]) -> Path:
        temp_dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        path = temp_dir / "test.ankiaddon"
        with zipfile.ZipFile(path, "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)
        return path

    def valid_files(self) -> dict[str, str]:
        return {
            "__init__.py": "",
            "manifest.json": json.dumps({"package": "test", "name": "Test"}),
            "config.json": "{}",
            "config.md": "# Config",
            "README.md": "# Test",
            "LICENSE": "AGPL-3.0-or-later",
        }

    def test_accepts_flat_release_archive(self) -> None:
        self.assertEqual(validator.validate(self.make_archive(self.valid_files())), [])

    def test_rejects_wrapper_and_anki_managed_state(self) -> None:
        files = {
            f"wrapped/{name}": content for name, content in self.valid_files().items()
        }
        files["wrapped/meta.json"] = "{}"

        errors = validator.validate(self.make_archive(files))

        self.assertTrue(any("missing root files" in error for error in errors))
        self.assertTrue(any("meta.json" in error for error in errors))

    def test_rejects_compiled_python_and_invalid_json(self) -> None:
        files = self.valid_files()
        files["config.json"] = "{"
        files["module.pyc"] = "compiled"

        errors = validator.validate(self.make_archive(files))

        self.assertTrue(any("compiled Python" in error for error in errors))
        self.assertTrue(any("invalid config.json" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
