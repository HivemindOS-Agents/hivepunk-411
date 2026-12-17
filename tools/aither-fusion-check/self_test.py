#!/usr/bin/env python3
import io
import contextlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checker as m

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def sub(i, **kw):
    d = {"id": i, "title": "t", "author": "a", "score": 1.5, "tags": ["x"]}
    d.update(kw)
    return d


def quiet(args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m.main(args)
    return rc, buf.getvalue()


with tempfile.TemporaryDirectory() as t:
    def w(name, text):
        p = os.path.join(t, name)
        with open(p, "w") as f:
            f.write(text if isinstance(text, str) else json.dumps(text))
        return p

    good = w("good.json", [sub("a"), sub("b")])
    check("clean exit0", quiet([good])[0] == 0)
    check("wrapped form ok", quiet([w("wr.json", {"submissions": [sub("z")]})])[0] == 0)
    check("single object ok", quiet([w("one.json", sub("q"))])[0] == 0)
    dup = w("dup.json", [sub("a"), sub("a")])
    rc, out = quiet([dup])
    check("duplicate exit2", rc == 2 and "duplicate id" in out)
    check("duplicate across files", quiet([good, w("o.json", [sub("b")])])[0] == 2)
    bad = sub("c"); del bad["title"]
    check("missing field exit2", quiet([w("m.json", [bad])])[0] == 2)
    check("bool score exit2", quiet([w("b.json", [sub("d", score=True)])])[0] == 2)
    check("string score exit2", quiet([w("s.json", [sub("d", score="1")])])[0] == 2)
    check("bad tags exit2", quiet([w("tg.json", [sub("d", tags=[1])])])[0] == 2)
    check("empty id exit2", quiet([w("e.json", [sub(" ")])])[0] == 2)
    check("non-object item exit2", quiet([w("n.json", [1])])[0] == 2)
    check("bad json exit2", quiet([w("bj.json", "{nope")])[0] == 2)
    rc, out = quiet([dup, "--json"])
    rep = json.loads(out)
    check("json report", rc == 2 and rep["ok"] is False and rep["submissions"] == 2 and len(rep["issues"]) == 1)
    rc, out = quiet([good, "--json"])
    check("json clean", rc == 0 and json.loads(out)["ok"] is True)
check("missing file exit2", quiet(["/nonexistent/x.json"])[0] == 2)
print("SELF-TEST FAILED (%d)" % len(fails) if fails else "SELF-TEST PASSED")
sys.exit(1 if fails else 0)
