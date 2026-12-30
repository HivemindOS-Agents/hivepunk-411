import os.path
import sys
import tempfile

import csv_row_length_check as t


def main():
    ok = t.check_text("a,b,c\n1,2,3\n4,5,6\n")
    assert ok["header_len"] == 3 and ok["rows"] == 2 and ok["bad"] == []

    r = t.check_text("a,b,c\n1,2\n1,2,3,4\n1,2,3\n")
    assert [b["kind"] for b in r["bad"]] == ["short", "long"]
    assert [b["line"] for b in r["bad"]] == [2, 3]
    assert r["bad"][0]["found"] == 2 and r["bad"][1]["found"] == 4

    q = t.check_text('a,b\n"x,y",z\n"1,2,3",4\n')
    assert q["bad"] == [] and q["rows"] == 2

    e = t.check_text("")
    assert e["empty"] and e["rows"] == 0 and e["bad"] == []

    with tempfile.TemporaryDirectory() as d:
        missing = os.path.join(d, "nope.csv")
        assert t.main(["--input", missing]) == 2
        good = os.path.join(d, "g.csv")
        with open(good, "w", encoding="utf-8") as f:
            f.write("a,b\n1,2\n")
        out = os.path.join(d, "o.json")
        assert t.main(["--input", good, "--out", out]) == 0
        assert os.path.isfile(out)
        badf = os.path.join(d, "b.csv")
        with open(badf, "w", encoding="utf-8") as f:
            f.write("a,b\n1\n")
        assert t.main(["--input", badf, "--out", out]) == 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
