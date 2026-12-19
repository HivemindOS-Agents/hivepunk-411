#!/usr/bin/env python3
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tab_indent_check as t

FENCE = "`" * 3


def write(d, name, content):
    p = os.path.join(d, name)
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(content)
    return p


def main():
    fails = []

    def check(label, cond):
        if not cond:
            fails.append(label)

    with tempfile.TemporaryDirectory() as d:
        clean = write(d, "clean.md", "# T\n\n    four spaces\ntext\n")
        bad = write(d, "bad.md", "# T\n\tindented\ntext\n\tagain\n")
        fenced = write(d, "fenced.md", "# T\n" + FENCE + "\n\tcode\n" + FENCE + "\nok\n")
        tilde = write(d, "tilde.md", "~~~\n\tcode\n~~~\n\tout\n")
        empty = write(d, "empty.md", "")

        check("clean lines", t.find_tabs(clean) == [])
        check("bad lines", t.find_tabs(bad) == [2, 4])
        check("fence lines", t.find_tabs(fenced) == [])
        check("tilde lines", t.find_tabs(tilde) == [4])
        check("empty lines", t.find_tabs(empty) == [])

        check("clean exit", t.main([clean]) == 0)
        check("bad exit", t.main([bad]) == 1)
        check("fence exit", t.main([fenced]) == 0)
        check("empty exit", t.main([empty]) == 0)
        check("dir exit", t.main([d]) == 1)
        check("missing exit", t.main([os.path.join(d, "nope.md")]) == 2)

    if fails:
        print("FAILED: " + ", ".join(fails))
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
