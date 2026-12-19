#!/usr/bin/env python3
"""Scan Markdown files for CRLF line endings (stdlib only).

Usage:
    python3 crlf_check.py <file-or-dir> [...]

Directories are scanned recursively for .md / .markdown files.
Each line ending in CRLF is reported as file:line.
Exit 0: no CRLF found. Exit 1: CRLF found. Exit 2: bad/missing path.
"""
import sys
from pathlib import Path

MARKDOWN_SUFFIXES = {".md", ".markdown"}


def find_markdown_files(paths):
    files = []
    for raw in paths:
        p = Path(raw)
        if not p.exists():
            print(f"{p}: no such file or directory", file=sys.stderr)
            return None
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and child.suffix.lower() in MARKDOWN_SUFFIXES:
                    files.append(child)
        else:
            files.append(p)
    return files


def crlf_lines(path):
    """Return 1-based line numbers whose terminator is CRLF."""
    data = Path(path).read_bytes()
    bad = []
    # Each b'\n' ends a line; if preceded by b'\r' that line used CRLF.
    line_no = 1
    i = 0
    while i < len(data):
        if data[i:i + 1] == b"\n":
            if i > 0 and data[i - 1:i] == b"\r":
                bad.append(line_no)
            line_no += 1
        i += 1
    return bad


def check_file(path):
    return crlf_lines(path)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: crlf_check.py <file-or-dir> [...]", file=sys.stderr)
        return 2
    files = find_markdown_files(argv)
    if files is None:
        return 2
    found = False
    for f in files:
        for line_no in crlf_lines(f):
            print(f"{f}:{line_no}")
            found = True
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
