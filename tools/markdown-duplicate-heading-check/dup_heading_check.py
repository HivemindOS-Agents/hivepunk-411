#!/usr/bin/env python3
"""Report duplicate ATX headings (same level, same text) within one Markdown file."""
import os
import re
import sys

HEAD = re.compile(r'^ {0,3}(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$')
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})')


def check_text(text):
    """Return list of (line_no, level, title, first_line) for repeats."""
    seen = {}
    out = []
    fence = None
    for n, line in enumerate(text.splitlines(), 1):
        f = FENCE.match(line)
        if f:
            mark = f.group(1)
            if fence is None:
                fence = mark[0]
            elif mark[0] == fence:
                fence = None
            continue
        if fence:
            continue
        m = HEAD.match(line)
        if not m:
            continue
        key = (len(m.group(1)), m.group(2).strip())
        if key in seen:
            out.append((n, key[0], key[1], seen[key]))
        else:
            seen[key] = n
    return out


def files(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, _, names in os.walk(p):
                for nm in sorted(names):
                    if nm.lower().endswith(('.md', '.markdown')):
                        yield os.path.join(root, nm)
        else:
            yield p


def main(argv):
    if not argv:
        print('usage: dup_heading_check.py PATH [PATH...]', file=sys.stderr)
        return 2
    found = False
    for f in files(argv):
        try:
            with open(f, encoding='utf-8', errors='replace') as fh:
                text = fh.read()
        except OSError as e:
            print(f'{f}: cannot read: {e}', file=sys.stderr)
            continue
        for n, lvl, title, first in check_text(text):
            found = True
            print(f'{f}:{n}: duplicate h{lvl} "{title}" (first at line {first})')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
