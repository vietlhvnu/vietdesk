"""Run the package checker's CLI with a synthetic build and no packages."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CHECKER = Path(__file__).resolve().parents[1] / "kiem_goi.py"


class PackageSelectionTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.settings = self.root / "settings.txt"
        self.settings.write_text(
            "VIETDESK_MAY_CHU=example.invalid\nVIETDESK_KHOA=" + "X" * 44 + "\n",
            encoding="utf-8",
        )

    def check_packages(self, *options):
        return subprocess.run(
            [sys.executable, "-X", "utf8", str(CHECKER), str(self.root),
             "--bien", str(self.settings), *options],
            capture_output=True, encoding="utf-8", timeout=15,
        )

    def test_rejects_invalid_selection_before_reading_settings(self):
        self.settings.unlink()
        for name in ("", "debb", "deb,typo", "apk,", " ,exe"):
            with self.subTest(name=name):
                result = self.check_packages("--chi", name)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("--chi", result.stderr)

    def test_typo_cannot_pass_an_empty_directory(self):
        result = self.check_packages("--chi", "debb")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("ĐẠT TẤT CẢ", result.stdout)

    def test_subset_checks_only_requested_packages(self):
        result = self.check_packages("--chi", "deb, exe")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("deb:", result.stdout)
        self.assertIn("exe:", result.stdout)
        self.assertNotIn("apk:", result.stdout)

    def test_default_checks_all_three_packages(self):
        result = self.check_packages()
        self.assertEqual(result.returncode, 1, result.stderr)
        for name in ("deb", "apk", "exe"):
            self.assertIn(name + ":", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
