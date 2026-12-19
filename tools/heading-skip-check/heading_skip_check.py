#!/usr/bin/env python3
"""Scan Markdown files for heading level skips (e.g. h1 then h3).

Stdlib only. Reports file:line for each skip. Exit 1 if any skip
is found, 0 if clean, 2 on usage / IO errors.

Usage:
    python3 heading_skip_check.py <file-or-dir> [...]
"""
import re
import sys
from pathlib import Path

HEADING_RE = re.compile(r"^(#{1,6})(?:[ \t]+(.*))?[ \t]*$")
BT = "`" * 3
TILDE = "~" * 3


def _fence_marker(stripped):
    if stripped.startswith(BT):
        return "`"
    if stripped.startswith(TILDE):
        return "~"
    return None


def check_file(path):
    """Return list of (line_number, prev_level, level, text) violations."""
    violations = []
    prev_level = None
    in_fence = False
    fence_char = None
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise SystemExit(f"{path}: cannot read: {exc}")
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        marker = _fence_marker(stripped)
        if in_fence:
            if marker == fence_char:
                in_fence = False
                fence_char = None
            continue
        if marker is not None:
            in_fence = True
            fence_char = marker
            continue
        m = HEADING_RE.match(line.rstrip())
        if not m:
            continue
        level = len(m.group(1))
        title = (m.group(2) or "").strip()
        if prev_level is not None and level > prev_level + 1:
            violations.append((lineno, prev_level, level, title))
        prev_level = level
    return violations


def iter_markdown_files(paths):
    files = []
    for p in paths:
        path = Path(p)
        if not path.exists():
            raise SystemExit(f"{p}: no such file or directory")
        if path.is_dir():
            files.extend(sorted(path.rglob("*.md")))
            files.extend(sorted(path.rglob("*.markdown")))
        elif path.is_file():
            files.append(path)
        else:
            raise SystemExit(f"{p}: not a file or directory")
    return files


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: python3 heading_skip_check.py <file-or-dir> [...]", file=sys.stderr)
        return 2
    files = iter_markdown_files(argv)
    found = 0
    for path in files:
        for lineno, prev, level, title in check_file(path):
            label = f" {title}" if title else ""
            print(f"{path}:{lineno}: heading level skip: h{prev} -> h{level}{label}")
            found += 1
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
