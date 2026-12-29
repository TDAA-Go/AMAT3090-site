#!/usr/bin/env python3
"""Fail if the generated Pages artifact contains private or unexpected material."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


PRIVATE_DIRS = {"chamber", "course-source", "meta", "output", "reference", "textbook", "vendor"}
RAW_SUFFIXES = {".bib", ".toml", ".typ"}
ALLOWED_PUBLIC_SUFFIXES = {".css", ".html", ".md", ".pdf", ".svg"}
TEST_ARTIFACT = re.compile(r"(^|[._/-])test([._/-]|$)", re.IGNORECASE)
DIFF_ARTIFACT = re.compile(r"\.diff(\.|$)", re.IGNORECASE)


def check_site(site_dir: Path) -> list[str]:
    errors: list[str] = []
    if not site_dir.exists():
        return [f"{site_dir} does not exist"]

    for path in sorted(site_dir.rglob("*")):
        if path == site_dir:
            continue
        rel = path.relative_to(site_dir)
        parts = rel.parts

        if any(part.startswith(".") for part in parts):
            errors.append(f"hidden file is not public-safe: {rel}")

        if any(part.lower() in PRIVATE_DIRS for part in parts):
            errors.append(f"private directory leaked into site: {rel}")

        if path.is_symlink():
            errors.append(f"symlink is not allowed in public site: {rel}")

        if TEST_ARTIFACT.search(rel.as_posix()):
            errors.append(f"test artifact leaked into site: {rel}")

        if DIFF_ARTIFACT.search(path.name):
            errors.append(f"diff review artifact leaked into site: {rel}")

        if path.is_file():
            suffix = path.suffix.lower()
            if suffix in RAW_SUFFIXES:
                errors.append(f"raw source file leaked into site: {rel}")
            elif suffix not in ALLOWED_PUBLIC_SUFFIXES:
                errors.append(f"unexpected file type in public site: {rel}")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site_dir", type=Path)
    args = parser.parse_args(argv)

    errors = check_site(args.site_dir)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
