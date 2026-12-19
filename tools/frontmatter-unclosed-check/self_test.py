#!/usr/bin/env python3
"""Self-test for frontmatter_check.py. No network, no arguments.
Creates temp Markdown samples, runs the tool's own code (import + CLI),
and exits 0 only when every check passes."""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import frontmatter_check as fc


def run_cli(*paths):
    return subprocess.run(
        [sys.executable, str(HERE / "frontmatter_check.py"), *[str(p) for p in paths]],
        capture_output=True, text=True,
    )


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}: {name}" + (f" -- {detail}" if detail and not ok else ""))
    return ok


def main():
    results = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        closed = td / "closed.md"
        closed.write_text("---\ntitle: ok\n---\n# Hello\n", encoding="utf-8")
        unclosed = td / "unclosed.md"
        unclosed.write_text("---\ntitle: never closed\n# Hello\n", encoding="utf-8")
        plain = td / "plain.md"
        plain.write_text("# Hello\n\nsome text\n", encoding="utf-8")
        body_dashes = td / "body.md"
        body_dashes.write_text("# Hello\n\n---\n\nmore text\n---\n", encoding="utf-8")

        # Direct function checks
        results.append(check("closed frontmatter passes (func)", fc.is_unclosed_frontmatter(closed) is False))
        results.append(check("unclosed frontmatter fails (func)", fc.is_unclosed_frontmatter(unclosed) is True))
        results.append(check("no frontmatter passes (func)", fc.is_unclosed_frontmatter(plain) is False))
        results.append(check("--- later in body not flagged (func)", fc.is_unclosed_frontmatter(body_dashes) is False))

        # CLI checks
        r = run_cli(closed)
        results.append(check("closed frontmatter passes (cli exit 0)", r.returncode == 0, r.stdout + r.stderr))
        r = run_cli(unclosed)
        results.append(check("unclosed fails (cli exit 1)", r.returncode == 1, r.stdout + r.stderr))
        results.append(check("unclosed reports file:line", f"{unclosed}:1" in r.stdout, r.stdout))
        r = run_cli(plain)
        results.append(check("no frontmatter passes (cli exit 0)", r.returncode == 0, r.stdout + r.stderr))
        r = run_cli(body_dashes)
        results.append(check("--- later in body not flagged (cli exit 0)", r.returncode == 0, r.stdout + r.stderr))
        r = run_cli(closed, plain, body_dashes)
        results.append(check("mixed clean set exits 0", r.returncode == 0, r.stdout + r.stderr))
        r = run_cli(closed, unclosed)
        results.append(check("mixed set with unclosed exits 1", r.returncode == 1, r.stdout + r.stderr))
        r = run_cli(td)
        results.append(check("directory scan finds the one unclosed file", r.returncode == 1 and f"{unclosed}:1" in r.stdout, r.stdout + r.stderr))

    if all(results):
        print("SELF-TEST PASSED")
        return 0
    print("SELF-TEST FAILED")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
