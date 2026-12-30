import sys
import tempfile
from os.path import join

import jsonl_field_presence as m


def write(d, name, text):
    p = join(d, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def main():
    fails = []

    def check(name, cond):
        if not cond:
            fails.append(name)

    with tempfile.TemporaryDirectory() as d:
        ok = write(d, "ok.jsonl", '{"a":1,"b":2}\n{"a":3,"b":null}\n')
        code, txt = m.run(ok, ["a", "b"])
        check("present exit0", code == 0)
        check("present summary", "checked 2 lines, 0 problems" in txt)

        miss = write(d, "miss.jsonl", '{"a":1}\n{"a":1,"b":2}\n')
        code, txt = m.run(miss, ["a", "b"])
        check("missing exit1", code == 1)
        check("missing msg", "line 1: missing: b" in txt)
        check("missing only line1", "line 2" not in txt)

        bad = write(d, "bad.jsonl", '{oops\n[1,2]\n"s"\n{"a":1}\n')
        code, txt = m.run(bad, ["a"])
        check("invalid exit1", code == 1)
        check("invalid json msg", "line 1: invalid JSON" in txt)
        check("array msg", "line 2: not a JSON object" in txt)
        check("string msg", "line 3: not a JSON object" in txt)
        check("valid line ok", "line 4" not in txt)

        blank = write(d, "blank.jsonl", '\n{"a":1}\n   \n\n{"a":2}\n')
        code, txt = m.run(blank, ["a"])
        check("blank exit0", code == 0)
        check("blank count", "checked 2 lines" in txt)

        multi = write(d, "multi.jsonl", '{"x":1}\n')
        code, txt = m.run(multi, ["a", "b"])
        check("multi missing", code == 1 and "missing: a, b" in txt)

        code, txt = m.run(join(d, "nope.jsonl"), ["a"])
        check("missing file exit2", code == 2)

        outp = join(d, "report.txt")
        code = m.main(["--input", miss, "--field", "a", "--field", "b", "--out", outp])
        check("main exit1", code == 1)
        with open(outp, encoding="utf-8") as f:
            check("out written", "missing: b" in f.read())
        code = m.main(["--input", join(d, "nope.jsonl"), "--field", "a"])
        check("main exit2", code == 2)

    if fails:
        print("FAILED: " + ", ".join(fails))
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
