#!/usr/bin/env python3
"""Self-test for harness_request_checker.py. Run alone: python3 self_test.py (no network)."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "harness_request_checker.py")
FAILURES = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        FAILURES.append(name)


def run(args):
    return subprocess.run([sys.executable, SCRIPT] + args, cwd=HERE, capture_output=True, text=True)


def good():
    return {"name": "Example Harness", "repo_url": "https://github.com/example/harness", "description": "Agent harness.", "license": "MIT", "task": "code repair", "dataset": "example-dataset", "metric": "pass rate", "contact": "owner"}


def main():
    sys.path.insert(0, HERE)
    import harness_request_checker as mod
    v, rows, errs = mod.verdict(good())
    check("unit good GO", v == "GO" and errs == [] and len(rows) == 8 and all(r["status"] == "ok" for r in rows))
    syn = {"title": "T", "github": "https://github.com/example/x", "description": "d", "license_url": "https://example.invalid/MIT", "task_type": "qa", "dataset_url": "ds", "evaluation_metric": "acc", "author": "a"}
    v, rows, errs = mod.verdict(syn)
    check("unit synonyms GO", v == "GO" and errs == [] and rows[0]["value"] == "T" and rows[1]["value"].startswith("https://"))
    bad = good(); del bad["metric"]
    v, rows, errs = mod.verdict(bad)
    check("unit missing metric NO-GO", v == "NO-GO" and any("metric" in e for e in errs) and [r for r in rows if r["field"] == "metric"][0]["status"] == "missing")
    badurl = good(); badurl["repo_url"] = "not a url"
    v, rows, errs = mod.verdict(badurl)
    check("unit bad repo url NO-GO", v == "NO-GO" and any("repo_url" in e for e in errs))
    check("unit non-object", mod.verdict([1, 2])[2] == ["request must be a JSON object"])
    with tempfile.TemporaryDirectory() as tmp:
        def write(name, obj):
            path = os.path.join(tmp, name)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(obj if isinstance(obj, str) else json.dumps(obj))
            return path
        good_path = write("good.json", good())
        r = run([good_path])
        check("cli good GO exit0", r.returncode == 0 and r.stdout.startswith("GO "))
        r = run(["--input", good_path])
        check("cli --input good GO exit0", r.returncode == 0 and r.stdout.startswith("GO "))
        r = run(["--json", good_path])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli good --json exit0", r.returncode == 0 and isinstance(out, dict) and out.get("verdict") == "GO" and out.get("ok") is True and len(out.get("rows", [])) == 8)
        r = run(["--export-rows", good_path])
        objs = []
        for ln in r.stdout.splitlines():
            try:
                objs.append(json.loads(ln))
            except ValueError:
                objs.append(None)
        check("cli export-rows good", r.returncode == 0 and len(objs) == 8 and objs[0] == {"field": "name", "value": "Example Harness", "required": True, "status": "ok"})
        r = run([write("missing.json", bad)])
        check("cli missing-field NO-GO exit2", r.returncode == 2 and r.stdout.startswith("NO-GO ") and "metric" in r.stdout)
        r = run(["--export-rows", write("missing2.json", bad)])
        check("cli export-rows NO-GO exit2 rows still emitted", r.returncode == 2 and "missing" in r.stdout)
        r = run([write("badurl.json", badurl)])
        check("cli bad-url exit2", r.returncode == 2 and "repo_url" in r.stdout)
        r = run([write("broken.json", "{no")])
        check("cli bad json exit2", r.returncode == 2 and "invalid JSON" in r.stdout)
        r = run([os.path.join(tmp, "absent.json")])
        check("cli missing file exit2", r.returncode == 2 and "cannot read" in r.stdout)
        r = run([write("list.json", [1, 2])])
        check("cli non-object exit2", r.returncode == 2 and "NO-GO" in r.stdout)
    r = run(["--help"])
    check("help exit0 lists flags", r.returncode == 0 and "--help" in r.stdout and "--json" in r.stdout and "--export-rows" in r.stdout and "--input" in r.stdout)
    real = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout))
    check("real flags found", {"--help", "--json", "--export-rows", "--input"} <= real)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("README commands", "python3 harness_request_checker.py --help" in readme and "python3 harness_request_checker.py --json" in readme and "python3 harness_request_checker.py --export-rows" in readme and "python3 harness_request_checker.py --input" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower() and "no network" in readme.lower())
    check("README flags match CLI", set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme)) <= real)
    check("README names discussion 55", "discussions/55" in readme)
    goal = open(os.path.join(HERE, "GOAL.md"), encoding="utf-8").read()
    check("GOAL sections", "## Checkable goal" in goal and "## Tasks" in goal and "## Current step" in goal)
    check("GOAL mentions opp and rows", "opp-411-81" in goal and "--export-rows" in goal and "leaderboard" in goal.lower() and "GO" in goal)
    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
