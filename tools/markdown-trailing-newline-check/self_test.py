import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trailing_newline_check as t

fails = []


def expect(name, cond):
    if not cond:
        fails.append(name)
    print(("ok   " if cond else "FAIL ") + name)


expect("good file", t.check_bytes(b"# T\n\ntext\n") is None)
expect("crlf good", t.check_bytes(b"a\r\nb\r\n") is None)
expect("missing newline", t.check_bytes(b"# T\ntext") == "missing final newline")
expect("two blank lines", t.check_bytes(b"a\n\n\n") == "multiple trailing blank lines")
expect("one extra blank", t.check_bytes(b"a\n\n") == "multiple trailing blank lines")
expect("whitespace blank", t.check_bytes(b"a\n  \n") == "multiple trailing blank lines")
expect("empty ok", t.check_bytes(b"") is None)
expect("only newline fails", t.check_bytes(b"\n") == "multiple trailing blank lines")

with tempfile.TemporaryDirectory() as d:
    sub = os.path.join(d, "sub")
    os.mkdir(sub)
    files = {
        "good.md": b"ok\n",
        "empty.md": b"",
        "nonl.md": b"x",
        "sub/blank.md": b"x\n\n\n",
        "skip.txt": b"x",
    }
    for n, c in files.items():
        with open(os.path.join(d, n), "wb") as fh:
            fh.write(c)
    bad = dict(t.scan([d]))
    names = sorted(os.path.basename(p) for p in bad)
    expect("dir scan finds two", names == ["blank.md", "nonl.md"])
    expect("exit 1 on bad", t.main([d]) == 1)
    expect("exit 0 on good", t.main([os.path.join(d, "good.md"), os.path.join(d, "empty.md")]) == 0)
    expect("exit 2 on missing", t.main([os.path.join(d, "nope.md")]) == 2)

sys.exit(1 if fails else 0)
