#!/usr/bin/env python3
"""Check relative links in Markdown files under a root directory.

Offline only. Markdown files are data and are never executed.
Exit 0 = every relative link resolves, 1 = missing targets were
found (report still written), 2 = usage/input/output error
(no output file is written).
"""
import argparse
import json
import os
import re
import sys
from urllib.parse import unquote

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]*)\)")
SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)


def parse_target(inner):
    s = inner.strip()
    if s.startswith("<"):
        end = s.find(">")
        return s[1:end] if end != -1 else s[1:]
    if not s:
        return ""
    return s.split()[0]


def is_external(target):
    return (target.startswith("#") or target.startswith("//")
            or bool(SCHEME_RE.match(target)))


def find_markdown(root):
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for name in sorted(filenames):
            if name.lower().endswith(".md"):
                found.append(os.path.join(dirpath, name))
    found.sort(key=lambda p: os.path.relpath(p, root).replace(os.sep, "/"))
    return found


def collect_rows(root):
    rows = []
    for path in find_markdown(root):
        source = os.path.relpath(path, root).replace(os.sep, "/")
        try:
            with open(path, encoding="utf-8") as fh:
                lines = fh.readlines()
        except (OSError, UnicodeDecodeError) as e:
            raise ValueError("cannot read %s: %s" % (source, e))
        base = os.path.dirname(path)
        for lineno, line in enumerate(lines, 1):
            for m in LINK_RE.finditer(line):
                target = parse_target(m.group(1))
                if target and is_external(target):
                    continue
                bare = target.split("#", 1)[0]
                decoded = unquote(bare)
                if decoded:
                    resolved_abs = os.path.normpath(os.path.join(base, decoded))
                else:
                    resolved_abs = os.path.normpath(base)
                resolved = os.path.relpath(resolved_abs, root).replace(os.sep, "/")
                exists = bool(decoded) and os.path.exists(resolved_abs)
                rows.append({
                    "source": source,
                    "line": lineno,
                    "target": target,
                    "resolved": resolved,
                    "status": "ok" if exists else "missing",
                })
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description="Check relative links in Markdown files under a root directory and report missing targets as deterministic JSONL.")
    p.add_argument("--root", required=True, help="root directory to scan recursively for .md files")
    p.add_argument("--out", default=None, help="write JSONL report here (default: stdout)")
    args = p.parse_args(argv)
    if not os.path.isdir(args.root):
        print("error: --root is not a directory: %s" % args.root, file=sys.stderr)
        return 2
    root = os.path.abspath(args.root)
    try:
        rows = collect_rows(root)
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    try:
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        else:
            sys.stdout.write(text)
    except OSError as e:
        print("error: cannot write output: %s" % e, file=sys.stderr)
        return 2
    if any(r["status"] == "missing" for r in rows):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
