# AMAT 3090 Quantum Computation Site

Public GitHub Pages site for **AMAT 3090: Quantum Computation** (HKUST(GZ), Spring 2026–27).

This repository contains the open-source static website shell only. Canonical course materials live in the private `GiggleLiu/AMAT3090` repository. The Pages workflow checks out a narrow, read-only sparse subset of public files (`config.toml`, `config.typ`, `coursedesign/{syllabus,schedule,course-plan}.typ`, `templates/{learning-sheet,qviz}.typ`, `week*/*.learning-sheet.typ`, `.claude/skills/tutor/SKILL.md`) at build time and publishes only generated public HTML and PDF artifacts.

## Local Fixture Build & Tests

```bash
python3 -m unittest discover
make build COURSE_SOURCE_DIR=tests/fixtures/course
scripts/check_public_site_artifacts.py _site
```

## Private Source Build

```bash
make build COURSE_SOURCE_DIR=vendor/course-source
```

## Required Secret

- `COURSE_SOURCE_SSH_KEY` (read-only deploy key on `GiggleLiu/AMAT3090`) or `COURSE_SOURCE_TOKEN` (read-only token scoped to `GiggleLiu/AMAT3090`).

Optionally, `SITE_DISPATCH_TOKEN` on `GiggleLiu/AMAT3090` triggers immediate `repository_dispatch` deploys on push; scheduled and manual `workflow_dispatch` builds run automatically as well.
