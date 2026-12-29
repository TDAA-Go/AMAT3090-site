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
WEEK_PDF_RE = re.compile(r"^week(?P<num>\d+)-(?P<stem>.+)\.pdf$")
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


def build_site(templates_dir: Path, course_root: Path, site_dir: Path) -> None:
    cfg_path = course_root / "config.toml"
    base_map = load_placeholders(cfg_path)

    pdf_dir = site_dir / "pdfs"
    viewer_tpl = (templates_dir / "viewer.html").read_text(encoding="utf-8")

    # Clean stale generated viewer pages before regenerating
    for old_html in site_dir.glob("week*-*.html"):
        old_html.unlink()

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

    # 2. Weekly learning-sheet PDF viewers
    pages: list[dict[str, str]] = []
    week_pdfs = sorted(
        pdf_dir.glob("week*-*.learning-sheet.pdf"),
        key=lambda p: int(WEEK_PDF_RE.match(p.name).group("num")) if WEEK_PDF_RE.match(p.name) else 0,
    )
    for pdf_path in week_pdfs:
        m = WEEK_PDF_RE.match(pdf_path.name)
        if not m:
            continue
        week_num = m.group("num")
        filename_no_ext = pdf_path.stem
        typ_candidates = sorted((course_root / f"week{week_num}").glob("*.learning-sheet.typ"))
        raw_title = extract_sheet_title(typ_candidates[0]) if typ_candidates else "Learning Sheet"

        viewer_name = f"{filename_no_ext}.html"
        mapping = {
            **base_map,
            "{{WEEK}}": f"Week {week_num}",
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
                "week": f"Week {week_num}",
                "weekNum": week_num,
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
