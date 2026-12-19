#!/usr/bin/env python3
"""Self-test for heading_skip_check. Run: python3 self_test.py
No network, no arguments. Exits 0 only when every check passes.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "heading_skip_check.py"
BT = "`" * 3


def run_tool(path):
    return subprocess.run(
        [sys.executable, str(TOOL), str(path)],
        capture_output=True, text=True, timeout=30,
    )


def main():
    failures = []

    def check(name, cond, detail=""):
        if cond:
            print(f"ok: {name}")
        else:
            print(f"FAIL: {name} {detail}")
            failures.append(name)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        # 1. Sequential headings pass.
        p = tmp / "seq.md"
        p.write_text("# Title\n\n## A\n\n### B\n\n## C\n", encoding="utf-8")
        r = run_tool(p)
        check("sequential headings pass", r.returncode == 0, f"rc={r.returncode} out={r.stdout!r} err={r.stderr!r}")

        # 2. Skipped level fails, with file:line of the skip.
        p = tmp / "skip.md"
        p.write_text("# Title\n\n### Deep\n", encoding="utf-8")
        r = run_tool(p)
        check("skipped level fails", r.returncode == 1, f"rc={r.returncode} out={r.stdout!r}")
        check("skipped level reports file:line", "skip.md:3:" in r.stdout, repr(r.stdout))
        check("skipped level mentions h1 -> h3", "h1 -> h3" in r.stdout, repr(r.stdout))

        # 3. First heading h2 passes, then h3 is sequential.
        p = tmp / "first_h2.md"
        p.write_text("## Section\n\n### Sub\n", encoding="utf-8")
        r = run_tool(p)
        check("first heading h2 passes", r.returncode == 0, f"rc={r.returncode} out={r.stdout!r}")

        # 4. Headings in code fences ignored: the fenced h4 would be
        #    a skip if counted, but the real next heading is h2.
        p = tmp / "fenced.md"
        p.write_text(
            "# Title\n\n" + BT + "\n#### Not a heading\n" + BT + "\n\n## Real\n",
            encoding="utf-8",
        )
        r = run_tool(p)
        check("headings in code fences ignored", r.returncode == 0, f"rc={r.returncode} out={r.stdout!r}")

        # 5. A real skip after a fence is still caught.
        p.write_text(
            "# Title\n\n" + BT + "\n## In fence\n" + BT + "\n\n### Deep\n",
            encoding="utf-8",
        )
        r = run_tool(p)
        check("real skip after fence still fails", r.returncode == 1, f"rc={r.returncode} out={r.stdout!r}")

    if failures:
        print(f"{len(failures)} check(s) failed")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
