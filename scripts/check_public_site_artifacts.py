#!/usr/bin/env python3
"""Fail if the generated Pages artifact contains private course material."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


PRIVATE_DIRS = {"chamber", "course-source", "meta", "output", "reference", "textbook", "vendor"}
RAW_SUFFIXES = {".bib", ".toml", ".typ"}
TEST_ARTIFACT = re.compile(r"(^|[.-])test(\.|-|$)", re.IGNORECASE)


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

        if any(part in PRIVATE_DIRS for part in parts):
            errors.append(f"private directory leaked into site: {rel}")

        if path.is_file() and path.suffix in RAW_SUFFIXES:
            errors.append(f"raw source file leaked into site: {rel}")

        if path.is_file() and path.suffix in {".html", ".pdf"} and TEST_ARTIFACT.search(path.name):
            errors.append(f"test artifact leaked into site: {rel}")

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
