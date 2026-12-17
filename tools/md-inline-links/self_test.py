#!/usr/bin/env python3
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import links as m

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


F = "~" * 3
text = "see [a](http://x.io) and [b](<http://y.io/p q> \"t\")\n" + F + "\n[no](http://skip)\n" + F + "\n[c](http://z.io 'title')\n"
check("extract", m.extract(text) == [(1, "http://x.io"), (1, "http://y.io/p q"), (5, "http://z.io")])
check("empty target", m.extract("[e]()") == [(1, "")])
with tempfile.TemporaryDirectory() as t:
    p = os.path.join(t, "a.md")
    with open(p, "w") as f:
        f.write("[a](http://x.io)\n")
    check("cli ok exit0", m.main([p]) == 0)
    with open(p, "w") as f:
        f.write("[a]()\n")
    check("cli empty exit1", m.main([p]) == 1)
check("missing file exit2", m.main(["/nonexistent.md"]) == 2)
print("SELF-TEST FAILED (%d)" % len(fails) if fails else "SELF-TEST PASSED")
sys.exit(1 if fails else 0)
