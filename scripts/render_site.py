#!/usr/bin/env python3
"""Render AMAT 3090 static website HTML pages from `.github/templates/` and `config.toml`."""

from __future__ import annotations

import argparse
import ast
import html
import json
import re
from pathlib import Path

try:
    import tomllib  # type: ignore[attr-defined]
except ModuleNotFoundError:
    tomllib = None  # type: ignore[assignment]


TITLE_RE = re.compile(r'^\s*title:\s*"([^"]*)"', re.MULTILINE)
WEEK_DIR_RE = re.compile(r"^week(?P<num>\d+)$")
TOML_KV_RE = re.compile(r'^\s*([A-Za-z0-9_-]+)\s*=\s*(".*")\s*$')

COURSE_DOCS = [
    ("syllabus", "Course Overview", "Course Syllabus"),
    ("schedule", "Course Overview", "Weekly Schedule"),
    ("course-plan", "Course Overview", "Course Plan"),
]


def parse_simple_toml(cfg_path: Path) -> dict[str, object]:
    if tomllib is not None:
        with cfg_path.open("rb") as f:
            return tomllib.load(f)
    data: dict[str, object] = {}
    for line in cfg_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        m = TOML_KV_RE.match(stripped)
        if m:
            data[m.group(1)] = ast.literal_eval(m.group(2))
    return data


def load_placeholders(cfg_path: Path) -> dict[str, str]:
    raw = parse_simple_toml(cfg_path)

    def esc(key: str, default: str = "") -> str:
        return html.escape(str(raw.get(key, default)))

    author = esc("textbook-author")
    title = esc("textbook-title")
    edition = esc("textbook-edition")
    short = esc("textbook-short") or author
    textbook_info = f"{author}, <em>{title}</em> ({edition})" if edition else f"{author}, <em>{title}</em>"

    return {
        "{{COURSE_CODE}}": esc("course-code"),
        "{{COURSE_NAME}}": esc("course-name"),
        "{{INSTRUCTOR}}": esc("instructor"),
        "{{INSTITUTION}}": esc("institution"),
        "{{TERM}}": esc("term"),
        "{{TEXTBOOK_SHORT}}": short,
        "{{TEXTBOOK_INFO}}": textbook_info,
        "{{SITE_URL}}": esc("site-url", "https://tdaa-go.github.io/AMAT3090-site/"),
        "{{CRYO_VOICE_URL}}": esc("cryo-voice-url", "#"),
    }


def apply_placeholders(template_text: str, mapping: dict[str, str]) -> str:
    out = template_text
    for k, v in mapping.items():
        out = out.replace(k, v)
    return out


def extract_sheet_title(typ_path: Path) -> str:
    if not typ_path.is_file():
        return "Learning Sheet"
    match = TITLE_RE.search(typ_path.read_text(encoding="utf-8"))
    return match.group(1) if match and match.group(1) else "Learning Sheet"


def discover_active_sheets(course_root: Path) -> list[tuple[int, Path]]:
    sheets: list[tuple[int, Path]] = []
    for wdir in course_root.iterdir():
        if not wdir.is_dir():
            continue
        m = WEEK_DIR_RE.match(wdir.name)
        if not m:
            continue
        num = int(m.group("num"))
        typ_path = wdir / f"{num}.learning-sheet.typ"
        if typ_path.is_file():
            sheets.append((num, typ_path))
    sheets.sort(key=lambda item: item[0])
    return sheets


def build_site(templates_dir: Path, course_root: Path, site_dir: Path) -> None:
    cfg_path = course_root / "config.toml"
    base_map = load_placeholders(cfg_path)

    pdf_dir = site_dir / "pdfs"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    viewer_tpl = (templates_dir / "viewer.html").read_text(encoding="utf-8")

    # Determine the exact allowlisted PDFs corresponding to current sources
    expected_pdfs: set[str] = set()
    for slug, _, _ in COURSE_DOCS:
        if (course_root / "coursedesign" / f"{slug}.typ").is_file():
            expected_pdfs.add(f"{slug}.pdf")

    active_sheets = discover_active_sheets(course_root)
    for num, _ in active_sheets:
        expected_pdfs.add(f"week{num}-{num}.learning-sheet.pdf")

    # Prune withdrawn or unapproved PDFs and stale viewer HTML pages
    for existing_pdf in list(pdf_dir.glob("*.pdf")):
        if existing_pdf.name not in expected_pdfs:
            existing_pdf.unlink()

    for old_html in list(site_dir.glob("week*-*.html")):
        old_html.unlink()
    for slug, _, _ in COURSE_DOCS:
        stale_doc_html = site_dir / f"{slug}.html"
        if f"{slug}.pdf" not in expected_pdfs and stale_doc_html.exists():
            stale_doc_html.unlink()

    # 1. Course overview PDF viewers (syllabus, schedule, course-plan)
    for slug, badge, doc_title in COURSE_DOCS:
        if (pdf_dir / f"{slug}.pdf").is_file():
            mapping = {
                **base_map,
                "{{WEEK}}": html.escape(badge),
                "{{TITLE}}": html.escape(doc_title),
                "{{FILENAME}}": slug,
            }
            (site_dir / f"{slug}.html").write_text(
                apply_placeholders(viewer_tpl, mapping),
                encoding="utf-8",
            )

    # 2. Weekly learning-sheet PDF viewers (strictly matching active sources)
    pages: list[dict[str, str]] = []
    for num, typ_path in active_sheets:
        filename_no_ext = f"week{num}-{num}.learning-sheet"
        pdf_path = pdf_dir / f"{filename_no_ext}.pdf"
        if not pdf_path.is_file():
            continue
        raw_title = extract_sheet_title(typ_path)
        viewer_name = f"{filename_no_ext}.html"
        mapping = {
            **base_map,
            "{{WEEK}}": f"Week {num}",
            "{{TITLE}}": html.escape(raw_title),
            "{{FILENAME}}": filename_no_ext,
        }
        (site_dir / viewer_name).write_text(
            apply_placeholders(viewer_tpl, mapping),
            encoding="utf-8",
        )
        pages.append(
            {
                "file": viewer_name,
                "pdf": pdf_path.name,
                "week": f"Week {num}",
                "weekNum": str(num),
                "title": html.escape(raw_title),
            }
        )

    # 3. About & Student Guide pages
    for page_name in ("about.html", "student-guide.html"):
        tpl = (templates_dir / page_name).read_text(encoding="utf-8")
        (site_dir / page_name).write_text(
            apply_placeholders(tpl, base_map),
            encoding="utf-8",
        )

    # 4. Index page with embedded PAGES_JSON and SESSIONS_JSON
    schedule_path = course_root / "coursedesign" / "session-schedule.json"
    sessions: list[dict[str, object]] = []
    if schedule_path.is_file():
        raw_sessions = json.loads(schedule_path.read_text(encoding="utf-8"))
        sessions = [
            {"week": e.get("week"), "sessionDatetime": e.get("session_datetime", "")}
            for e in raw_sessions
        ]

    index_tpl = (templates_dir / "index.html").read_text(encoding="utf-8")
    index_map = {
        **base_map,
        "{{PAGES_JSON}}": json.dumps(pages, ensure_ascii=False, separators=(",", ":")),
        "{{SESSIONS_JSON}}": json.dumps(sessions, ensure_ascii=False, separators=(",", ":")),
    }
    (site_dir / "index.html").write_text(
        apply_placeholders(index_tpl, index_map),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--templates", type=Path, default=Path(".github/templates"))
    parser.add_argument("--course-root", type=Path, default=Path("."))
    parser.add_argument("--site-dir", type=Path, default=Path("_site"))
    args = parser.parse_args()
    build_site(args.templates, args.course_root, args.site_dir)


if __name__ == "__main__":
    main()
