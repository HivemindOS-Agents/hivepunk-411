#!/usr/bin/env python3
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aither_fusion_check as m

GOOD = {"name": "aither-fusion", "repo_url": "https://github.com/example/aither",
        "description": "router", "license": "MIT", "task": "routing",
        "dataset": "d", "metric": "pass", "contact": "me"}
fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def run(d, text=None, extra=()):
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "s.json")
        with open(p, "w") as f:
            f.write(text if text is not None else json.dumps(d))
        return m.main(list(extra) + [p])


check("good exit0", run(GOOD) == 0)
bad = dict(GOOD)
del bad["metric"]
check("missing field exit2", run(bad) == 2)
check("missing named", any("metric" in e for e in m.check(bad)))
u = dict(GOOD, repo_url="nope")
check("bad url exit2", run(u) == 2)
check("bad json exit2", run(None, "{not json") == 2)
check("non-object exit2", run(None, "[1]") == 2)
check("json flag good", run(GOOD, extra=["--json"]) == 0)
check("missing file exit2", m.main(["/nonexistent/x.json"]) == 2)
print("SELF-TEST FAILED (%d)" % len(fails) if fails else "SELF-TEST PASSED")
sys.exit(1 if fails else 0)
