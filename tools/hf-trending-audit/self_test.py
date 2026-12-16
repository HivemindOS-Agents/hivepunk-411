#!/usr/bin/env python3
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit as m

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def rows(objs):
    return {m._key(o): o for o in objs}


old_objs = [
    {"id": "a", "likes": 10, "name": "a"},
    {"id": "b", "likes": 5, "name": "b"},
    {"id": "c", "likes": 1, "name": "c"},
    {"id": "d", "likes": 7, "name": "d"},
]
new_objs = [
    {"name": "a", "likes": 10, "id": "a"},
    {"id": "b", "likes": 99, "name": "b"},
    {"id": "c", "likes": 2, "name": "c"},
    {"id": "e", "likes": 3, "name": "e"},
]
rep = m.diff(rows(old_objs), rows(new_objs))
check("diff added count", rep["counts"]["added"] == 1 and rep["added"] == ["e"])
check("diff removed count", rep["counts"]["removed"] == 1 and rep["removed"] == ["d"])
check("diff changed count", rep["counts"]["changed"] == 2 and rep["changed"] == ["b", "c"])
check("diff unchanged count", rep["counts"]["unchanged"] == 1 and rep["unchanged"] == ["a"])
check("key order not changed", m._canon(old_objs[0]) == m._canon(new_objs[0]))
check("identical diff changed 0", m.diff(rows(old_objs), rows(old_objs))["counts"]["changed"] == 0)
check("empty diff", m.diff({}, {})["counts"] == {"added": 0, "removed": 0, "changed": 0, "unchanged": 0, "old": 0, "new": 0})
check("nested value changed", m.diff(rows([{"id": "x", "m": {"a": 1}}]), rows([{"id": "x", "m": {"a": 2}}]))["counts"]["changed"] == 1)
check("name fallback key", m._key({"name": "repo/x"}) == "repo/x")

with tempfile.TemporaryDirectory() as t:
    po = os.path.join(t, "old.jsonl")
    pn = os.path.join(t, "new.jsonl")
    with open(po, "w") as f:
        f.write("\n".join(json.dumps(o) for o in old_objs) + "\n")
    with open(pn, "w") as f:
        f.write("\n".join(json.dumps(o) for o in new_objs) + "\n")
    check("cli text exit0 changed2", m.main([po, pn]) == 0)
    check("cli json exit0", m.main([po, pn, "--json"]) == 0)
    loaded, errs = m.load(pn)
    check("load ok", errs == [] and len(loaded) == 4)
    with open(pn, "w") as f:
        f.write("{bad json\n")
    check("bad json exit2", m.main([po, pn]) == 2)
check("missing file exit2", m.main(["/nonexistent/old.jsonl", "/nonexistent/new.jsonl"]) == 2)
print("SELF-TEST FAILED (%d)" % len(fails) if fails else "SELF-TEST PASSED")
sys.exit(1 if fails else 0)
