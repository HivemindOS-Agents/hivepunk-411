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


def quiet(args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m.main(args)
    return rc, buf.getvalue()


def doc(pairs):
    return {"openapi": "3.1.0", "info": {"title": "t", "version": "1"},
            "paths": {p: {meth: {"operationId": oid}} for p, meth, oid in pairs}}


old_doc = doc([("/a", "get", "getA"), ("/b", "post", "postB"), ("/c", "get", "getC")])
new_doc = doc([("/a", "get", "getA"), ("/b2", "post", "postB"), ("/d", "get", "getD")])
rep = m.diff(m.extract_from_doc(old_doc), m.extract_from_doc(new_doc))
check("extract locations", m.extract_from_doc(old_doc)["postB"] == ["POST /b"])
check("added", rep["added"] == ["getD"])
check("removed", rep["removed"] == ["getC"])
check("moved", [x["id"] for x in rep["moved"]] == ["postB"])
check("unchanged", rep["unchanged"] == ["getA"])
check("clean false on drift", rep["clean"] is False)
check("identical clean", m.diff(m.extract_from_doc(old_doc), m.extract_from_doc(old_doc))["clean"] is True)
dup = {"id1": ["GET /a", "GET /b"], "id2": ["GET /x"]}
check("duplicates detected", len(m.diff(dup, dup)["duplicates"]) == 1)
check("list extract", m.extract_from_list(["x", {"operationId": "y"}, 1]) == {"x": ["list[0]"], "y": ["list[1]"]})

with tempfile.TemporaryDirectory() as t:
    def w(name, obj):
        p = os.path.join(t, name)
        with open(p, "w") as f:
            f.write(obj if isinstance(obj, str) else json.dumps(obj))
        return p
    po, pn = w("old.json", old_doc), w("new.json", new_doc)
    rc, out = quiet([po, pn])
    check("cli drift exit2", rc == 2 and "added getD" in out)
    rc, out = quiet([po, po])
    check("cli clean exit0", rc == 0 and "added=0" in out)
    rc, out = quiet([po, pn, "--json"])
    rep2 = json.loads(out)
    check("json report", rc == 2 and rep2["ok"] is False and rep2["counts"]["moved"] == 1)
    rc, out = quiet([po, po, "--json"])
    check("json clean", rc == 0 and json.loads(out)["ok"] is True)
    pl = w("list.txt", "getA\npostB\n")
    check("txt list vs doc drift exit2", quiet([pl, pn])[0] == 2)
    check("txt list identical exit0", quiet([w("l2.txt", "getA\npostB\n"), pl])[0] == 0)
    check("bad json exit2", quiet([po, w("bad.json", "{nope")])[0] == 2)
    check("non-openapi exit2", quiet([w("e.json", {"hello": 1}), pn])[0] == 2)
check("missing file exit2", quiet(["/nonexistent/a.json", "/nonexistent/b.json"])[0] == 2)
print("SELF-TEST FAILED (%d)" % len(fails) if fails else "SELF-TEST PASSED")
sys.exit(1 if fails else 0)
