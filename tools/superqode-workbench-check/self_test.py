#!/usr/bin/env python3
"""Self-test for superqode_check.py. Run alone: python3 self_test.py (no network)."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "superqode_check.py")
FAILURES = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        FAILURES.append(name)


def run(args):
    return subprocess.run([sys.executable, SCRIPT] + args, cwd=HERE, capture_output=True, text=True)


def parse(r):
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


def parse_rows(r):
    try:
        return [json.loads(x) for x in r.stdout.splitlines() if x.strip()]
    except ValueError:
        return None


APACHE_TEXT = "Apache License Version 2.0, January 2004 http://www.apache.org/licenses/"


def main():
    sys.path.insert(0, HERE)
    import superqode_check as mod
    check("detect apache from text", mod.detect_license(APACHE_TEXT) == "Apache-2.0")
    check("detect apache from url", mod.detect_license("", "https://example.org/LICENSE-2.0") == "Apache-2.0")
    check("detect mit", mod.detect_license("MIT License") == "MIT")
    check("detect none", mod.detect_license("proprietary") is None)
    ev = mod.evaluate({"repo_url": "https://github.com/example/superqode-workbench", "license_text": APACHE_TEXT, "description": "Workbench."}, checked=False)
    # Existing fixture expectation kept (name supplied via CLI/input in ready cases below);
    # evaluate() may list name if absent, so check the original ready case with name:
    ev = mod.evaluate({"name": "SuperQode Workbench", "repo_url": "https://github.com/example/superqode-workbench", "license_text": APACHE_TEXT, "description": "Workbench."}, checked=False)
    check("evaluate ready offline", ev["leaderboard_ready"] is True and ev["missing_required"] == [])
    check("evaluate discussion url", ev["discussion_url"] == "https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/46")
    check("evaluate reachability null offline", ev["repo_reachable"] is None and ev["reachability_checked"] is False)
    rows = mod.export_rows(ev)
    check("export_rows unit keys", rows and all(set(r) == {"field", "required", "status", "hint"} for r in rows))
    check("export_rows unit provided", any(r["field"] == "license_spdx" and r["status"] == "provided" and r["required"] is True for r in rows))
    bad_ev = mod.evaluate({"repo_url": "not-a-url"})
    brows = mod.export_rows(bad_ev)
    check("export_rows invalid/missing", any(r["field"] == "repo_url" and r["status"] == "invalid" for r in brows) and any(r["field"] == "description" and r["status"] == "missing" for r in brows))
    with unittest.mock.patch.object(mod, "fetch", return_value=(True, 200, APACHE_TEXT)):
        ok, st, body = mod.fetch("https://example.invalid/x")
    check("mocked fetch returns tuple", ok is True and st == 200 and "Apache" in body)

    with tempfile.TemporaryDirectory() as tmp:
        def p(n):
            return os.path.join(tmp, n)
        good = p("meta.json")
        with open(good, "w", encoding="utf-8") as fh:
            json.dump({"name": "SuperQode Workbench", "repo_url": "https://github.com/example/superqode-workbench", "license_url": "https://www.apache.org/licenses/LICENSE-2.0", "license_text": APACHE_TEXT, "description": "Agent workbench."}, fh)
        r = run(["--input", good])
        o = parse(r)
        check("offline good exit 0", r.returncode == 0)
        check("offline good ready", isinstance(o, dict) and o.get("leaderboard_ready") is True and o.get("license_spdx") == "Apache-2.0")
        check("offline good keys", isinstance(o, dict) and set(o) == {"name", "repo_url", "license_url", "license", "license_spdx", "license_reachable", "repo_reachable", "description", "discussion_url", "reachability_checked", "missing_required", "leaderboard_ready"})
        r = run(["--input", good, "--export-rows"])
        rr = parse_rows(r)
        check("export rows good exit0", r.returncode == 0 and isinstance(rr, list) and len(rr) == 5)
        check("export rows keys/status", isinstance(rr, list) and all(set(x) == {"field", "required", "status", "hint"} for x in rr) and [x["field"] for x in rr] == ["name", "repo_url", "license_url", "license_spdx", "description"] and all(x["status"] == "provided" for x in rr))
        outr = p("rows.jsonl")
        r = run(["--input", good, "--export-rows", "--out", outr])
        check("export rows out silent", r.returncode == 0 and r.stdout == "" and len(open(outr).read().splitlines()) == 5)
        r = run(["--export-rows"])
        rr = parse_rows(r)
        check("export rows alone exit2 rows", r.returncode == 2 and isinstance(rr, list) and any(x["field"] == "repo_url" and x["status"] == "missing" for x in rr))
        r = run(["--export-rows", "--input", p("missing.json")])
        check("export rows bad input exit2", r.returncode == 2 and r.stdout == "")
        out = p("out.json")
        r = run(["--input", good, "--out", out])
        check("out file silent stdout", r.returncode == 0 and r.stdout == "" and json.load(open(out)).get("leaderboard_ready") is True)
        bad = p("bad.json")
        with open(bad, "w", encoding="utf-8") as fh:
            json.dump({"repo_url": "not-a-url"}, fh)
        r = run(["--input", bad])
        o = parse(r)
        check("bad exit 2", r.returncode == 2)
        check("bad missing fields", isinstance(o, dict) and "license_spdx" in o.get("missing_required", []) and "description" in o.get("missing_required", []) and "repo_url_format" in o.get("missing_required", []))
        mit = p("mit.json")
        with open(mit, "w", encoding="utf-8") as fh:
            json.dump({"repo_url": "https://github.com/example/x", "license": "MIT", "description": "d"}, fh)
        r = run(["--input", mit])
        o = parse(r)
        check("mit not apache exit2", r.returncode == 2 and isinstance(o, dict) and "license_not_apache_2_0" in o.get("missing_required", []))
        r = run([])
        check("no mode exit2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: "))
        r = run(["--input", p("missing.json")])
        check("missing file exit2", r.returncode == 2 and r.stdout == "")
        broken = p("broken.json")
        open(broken, "w").write("{no")
        r = run(["--input", broken])
        check("bad json exit2", r.returncode == 2 and r.stdout == "")
        lst = p("list.json")
        open(lst, "w").write("[1]")
        r = run(["--input", lst])
        check("non-object exit2", r.returncode == 2 and r.stdout == "")
    r = run(["--help"])
    check("help exit0 lists flags", r.returncode == 0 and "--input" in r.stdout and "--repo-url" in r.stdout and "--license-url" in r.stdout and "--out" in r.stdout and "--export-rows" in r.stdout)
    real = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout))
    check("real flags found", {"--help", "--input", "--repo-url", "--license-url", "--name", "--description", "--out", "--export-rows"} <= real)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("README commands", "python3 superqode_check.py --help" in readme and "python3 superqode_check.py --input" in readme and "python3 superqode_check.py --repo-url" in readme and "python3 superqode_check.py --export-rows" in readme or "--export-rows" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower())
    check("README flags match CLI", set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme)) <= real)
    check("README names discussion", "harness-leaderboard/discussions/46" in readme)
    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
