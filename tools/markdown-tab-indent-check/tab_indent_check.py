#!/usr/bin/env python3
"""Report file:line for every Markdown line that starts with a tab, skipping fenced code blocks.

Exit codes: 0 none found, 1 found, 2 missing path.
"""
import os
import re
import sys

EXTS = (".md", ".markdown")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def find_tabs(path):
    """Return list of 1-based line numbers starting with a tab, outside fences."""
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as f:
        text = f.read()
    hits = []
    fence_char = None
    fence_len = 0
    for n, line in enumerate(text.splitlines(), 1):
        m = FENCE_RE.match(line)
        if fence_char is None:
            if m:
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                continue
            if line.startswith("\t"):
                hits.append(n)
        else:
            if m and m.group(1)[0] == fence_char and len(m.group(1)) >= fence_len \
                    and line.strip() == m.group(1).strip():
                fence_char = None
                fence_len = 0
    return hits


def collect(path):
    if os.path.isfile(path):
        return [path]
    out = []
    for root, dirs, files in os.walk(path):
        dirs.sort()
        for name in sorted(files):
            if name.lower().endswith(EXTS):
                out.append(os.path.join(root, name))
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("usage: tab_indent_check.py PATH [PATH ...]", file=sys.stderr)
        return 2
    for p in argv:
        if not os.path.exists(p):
            print("missing path: %s" % p, file=sys.stderr)
            return 2
    found = False
    for p in argv:
        for f in collect(p):
            for n in find_tabs(f):
                print("%s:%d: line starts with a tab" % (f, n))
                found = True
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
