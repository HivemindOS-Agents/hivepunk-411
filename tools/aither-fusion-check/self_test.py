#!/usr/bin/env python3
import contextlib
import io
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


def sub(name, **kw):
    d = {"name": name, "repo_url": "https://example.com/repo", "description": "d",
         "license": "MIT", "task": "t", "dataset": "ds", "metric": "acc",
         "contact": "a@example.com"}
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
    syn = {"title": "s", "url": "http://example.org/r", "description": "d", "license": "MIT",
           "task_type": "t", "dataset_url": "ds", "evaluation_metric": "m", "author": "me"}
    check("synonyms ok", quiet([w("syn.json", syn)])[0] == 0)
    check("tiers ok", quiet([w("ti.json", [sub("t1", tiers=["gold"])])])[0] == 0)
    dup = w("dup.json", [sub("a"), sub("a")])
    rc, out = quiet([dup])
    check("duplicate exit2", rc == 2 and "duplicate id" in out)
    check("duplicate id field", quiet([w("di.json", [sub("x", id="same"), sub("y", id="same")])])[0] == 2)
    check("duplicate across files", quiet([good, w("o.json", [sub("b")])])[0] == 2)
    bad = sub("c"); del bad["license"]
    check("missing field exit2", quiet([w("m.json", [bad])])[0] == 2)
    check("bad url exit2", quiet([w("u.json", [sub("d", repo_url="not-a-url")])])[0] == 2)
    check("ftp url exit2", quiet([w("u2.json", [sub("d", repo_url="ftp://example.com")])])[0] == 2)
    check("hostless url exit2", quiet([w("u3.json", [sub("d", repo_url="https://localhost")])])[0] == 2)
    check("empty tiers exit2", quiet([w("te.json", [sub("d", tiers=[])])])[0] == 2)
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
