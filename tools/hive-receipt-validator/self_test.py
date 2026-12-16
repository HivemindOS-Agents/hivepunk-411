#!/usr/bin/env python3
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hive_receipt_validator as m

GOOD = {"title": "Harbor run command", "source_url": "https://example.com/docs",
        "retrieved": "2026-12-16", "claim": "harbor run -d dataset",
        "status": "confirmed", "evidence": ["README snippet"]}
fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def run(d, text=None, extra=()):
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "r.json")
        with open(p, "w") as f:
            f.write(text if text is not None else json.dumps(d))
        return m.main(list(extra) + [p])


check("good exit0", run(GOOD) == 0)
check("good check empty", m.check(GOOD) == [])
check("json flag good exit0", run(GOOD, extra=["--json"]) == 0)
bad = dict(GOOD); del bad["claim"]
check("missing field exit2", run(bad) == 2)
check("missing field named", any("claim" in e for e in m.check(bad)))
check("bad url exit2", run(dict(GOOD, source_url="nope")) == 2)
check("bad date exit2", run(dict(GOOD, retrieved="16/12/2026")) == 2)
check("bad status exit2", run(dict(GOOD, status="yes")) == 2)
check("empty evidence exit2", run(dict(GOOD, evidence=[])) == 2)
check("evidence non-string exit2", run(dict(GOOD, evidence=[1])) == 2)
check("empty title exit2", run(dict(GOOD, title="  ")) == 2)
check("bad json exit2", run(None, "{not json") == 2)
check("non-object exit2", run(None, "[1]") == 2)
check("datetime retrieved ok", run(dict(GOOD, retrieved="2026-12-16T10:00:00")) == 0)
check("partial status ok", run(dict(GOOD, status="partial")) == 0)
check("missing file exit2", m.main(["/nonexistent/x.json"]) == 2)
print("SELF-TEST FAILED (%d)" % len(fails) if fails else "SELF-TEST PASSED")
sys.exit(1 if fails else 0)
