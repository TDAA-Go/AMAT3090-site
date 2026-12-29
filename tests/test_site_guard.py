from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "check_public_site_artifacts",
    ROOT / "scripts" / "check_public_site_artifacts.py",
)
assert SPEC and SPEC.loader
GUARD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GUARD)


class PublicSiteArtifactGuardTests(unittest.TestCase):
    def test_clean_site_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "pdfs").mkdir()
            (site / "index.html").write_text("<html></html>", encoding="utf-8")
            (site / "pdfs" / "week1-1.learning-sheet.pdf").write_bytes(b"%PDF-1.5")
            (site / "pdfs" / "syllabus.pdf").write_bytes(b"%PDF-1.5")
            self.assertEqual(GUARD.check_site(site), [])

    def test_rejects_test_pdf_and_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "pdfs").mkdir()
            (site / "pdfs" / "week1-1.test.pdf").write_bytes(b"%PDF-1.5")
            (site / "week1-1.test.html").write_text("<html></html>", encoding="utf-8")
            errors = GUARD.check_site(site)
            self.assertEqual(len(errors), 2)
            self.assertTrue(all("test artifact leaked" in e for e in errors))

    def test_rejects_raw_sources_dotfiles_and_private_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "config.toml").write_text("", encoding="utf-8")
            (site / "sheet.typ").write_text("", encoding="utf-8")
            (site / ".secret").write_text("", encoding="utf-8")
            (site / "textbook").mkdir()
            (site / "textbook" / "ch1.md").write_text("", encoding="utf-8")
            errors = GUARD.check_site(site)
            self.assertGreaterEqual(len(errors), 4)


if __name__ == "__main__":
    unittest.main()
