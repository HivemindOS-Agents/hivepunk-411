#!/usr/bin/env python3
"""Scan Markdown files for unclosed frontmatter.

Frontmatter is detected only when line 1 is exactly '---' (after stripping
whitespace). It is unclosed when no later line is exactly '---'.
Standard library only. Exit 1 if any unclosed file is found, 0 if clean,
2 on a missing/unreadable path.
"""
import sys
from pathlib import Path


def is_unclosed_frontmatter(path):
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        raise
    lines = text.splitlines()
    if not lines:
        return False
    if lines[0].strip() != "---":
        return False
    for line in lines[1:]:
        if line.strip() == "---":
            return False
    return True


def collect_files(paths):
    files = []
    for raw in paths:
        p = Path(raw)
        if not p.exists():
            raise FileNotFoundError(str(p))
        if p.is_dir():
            files.extend(sorted(q for q in p.rglob("*") if q.is_file() and q.suffix.lower() == ".md"))
        else:
            files.append(p)
    return files


def scan(paths):
    """Return list of 'file:line' report strings for unclosed files."""
    reports = []
    for f in collect_files(paths):
        if is_unclosed_frontmatter(f):
            reports.append(f"{f}:1: unclosed frontmatter")
    return reports


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or "-h" in argv or "--help" in argv:
        print("usage: python3 frontmatter_check.py <file-or-dir> [...]")
        print("Scans Markdown files for frontmatter starting with --- on line 1")
        print("with no closing --- line. Exits 1 if found, 0 if clean.")
        return 0 if argv else 2
    try:
        reports = scan(argv)
    except (FileNotFoundError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for line in reports:
        print(line)
    return 1 if reports else 0


if __name__ == "__main__":
    raise SystemExit(main())
