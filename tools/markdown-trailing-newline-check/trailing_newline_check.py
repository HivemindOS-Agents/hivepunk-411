#!/usr/bin/env python3
"""Report Markdown files that do not end with exactly one newline."""
import os
import sys

EXTS = (".md", ".markdown")


def check_bytes(data):
    """Return None if OK, else a reason string."""
    if len(data) == 0:
        return None
    if not data.endswith(b"\n"):
        return "missing final newline"
    body = data[:-1]
    # strip a trailing CR of CRLF endings
    if body.endswith(b"\r"):
        body = body[:-1]
    # last line (before final newline) blank => extra blank line at end
    last = body.rsplit(b"\n", 1)[-1]
    if last.strip(b" \t\r") == b"":
        return "multiple trailing blank lines"
    return None


def iter_files(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs.sort()
                for f in sorted(files):
                    if f.lower().endswith(EXTS):
                        yield os.path.join(root, f)
        else:
            yield p


def scan(paths):
    """Return list of (path, reason). Raises OSError on unreadable file."""
    bad = []
    for f in iter_files(paths):
        with open(f, "rb") as fh:
            reason = check_bytes(fh.read())
        if reason:
            bad.append((f, reason))
    return bad


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print("usage: trailing_newline_check.py PATH [PATH ...]", file=sys.stderr)
        return 2
    for a in args:
        if not os.path.exists(a):
            print("error: no such path: %s" % a, file=sys.stderr)
            return 2
    try:
        bad = scan(args)
    except OSError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    for f, r in bad:
        print("%s: %s" % (f, r))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
