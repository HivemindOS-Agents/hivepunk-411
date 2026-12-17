#!/usr/bin/env python3
"""List inline Markdown links as 'LINE: URL'. Offline, stdlib only.
Skips fenced code blocks. Exit 1 if any link has an empty target, else 0."""
import re
import sys

LINK = re.compile(r'\[[^\]]*\]\(([^)]*)\)')


def extract(text):
    out = []
    fence = None
    for n, line in enumerate(text.splitlines(), 1):
        s = line.lstrip()
        if s.startswith("~~~") or s.startswith("`" * 3):
            mark = s[:3]
            if fence is None:
                fence = mark
            elif fence == mark:
                fence = None
            continue
        if fence:
            continue
        for m in LINK.finditer(line):
            raw = m.group(1).strip()
            if raw.startswith("<") and ">" in raw:
                url = raw[1:raw.index(">")]
            else:
                url = raw.split()[0] if raw else ""
            out.append((n, url))
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: links.py FILE.md")
        return 2
    try:
        with open(argv[0], encoding="utf-8") as fh:
            links = extract(fh.read())
    except (OSError, UnicodeDecodeError) as e:
        print("error: %s" % e)
        return 2
    bad = 0
    for n, u in links:
        print("%d: %s" % (n, u))
        if not u:
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
