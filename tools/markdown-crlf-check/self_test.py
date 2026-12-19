#!/usr/bin/env python3
"""Self-test: run with no arguments, no network. Exits 0 only if all pass."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crlf_check import crlf_lines, main  # noqa: E402

FAILURES = []


def check(name, got, want):
    if got != want:
        FAILURES.append(f"{name}: got {got!r}, want {want!r}")
        print(f"FAIL {name}: got {got!r}, want {want!r}")
    else:
        print(f"ok {name}")


def write(tmp, name, data):
    p = Path(tmp) / name
    p.write_bytes(data)
    return p


def main_test():
    with tempfile.TemporaryDirectory() as tmp:
        lf = write(tmp, "clean.md", b"# Title\n\nText\n")
        check("clean LF lines", crlf_lines(lf), [])
        check("clean LF exit", main([str(lf)]), 0)

        crlf = write(tmp, "crlf.md", b"# Title\r\n\r\nText\r\n")
        check("CRLF lines", crlf_lines(crlf), [1, 2, 3])
        check("CRLF exit", main([str(crlf)]), 1)

        mixed = write(tmp, "mixed.md", b"one\n two\r\nthree\nfour\r\n")
        check("mixed lines", crlf_lines(mixed), [2, 4])
        check("mixed exit", main([str(mixed)]), 1)

        empty = write(tmp, "empty.md", b"")
        check("empty lines", crlf_lines(empty), [])
        check("empty exit", main([str(empty)]), 0)

        # Directory recursion finds the CRLF files above.
        check("dir exit", main([tmp]), 1)

        lone_cr = write(tmp, "lonecr.md", b"a\rb\n")
        check("lone CR ignored", crlf_lines(lone_cr), [])

    if FAILURES:
        print(f"{len(FAILURES)} check(s) failed")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main_test())
