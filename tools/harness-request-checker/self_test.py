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


def pinned():
    d = good()
    d.update({"version": "v1.2.3", "checksum": "a" * 64, "claimed_scores": {"pass rate": 87.5}})
    return d


def rows_by(rows, field):
    return [r for r in rows if r["field"] == field]


def main():
    sys.path.insert(0, HERE)
    import harness_request_checker as mod
    v, rows, errs = mod.verdict(good())
    check("unit good GO", v == "GO" and errs == [] and len(rows) == 8 and all(r["status"] == "ok" for r in rows))
    syn = {"title": "T", "github": "https://github.com/example/x", "description": "d", "license_url": "https://example.invalid/MIT", "task_type": "qa", "dataset_url": "example-ds", "evaluation_metric": "acc", "author": "a"}
    v, rows, errs = mod.verdict(syn)
    check("unit synonyms GO", v == "GO" and errs == [] and rows[0]["value"] == "T" and rows[1]["value"].startswith("https://"))
    bad = good(); del bad["metric"]
    v, rows, errs = mod.verdict(bad)
    check("unit missing metric NO-GO", v == "NO-GO" and any("metric" in e for e in errs) and rows_by(rows, "metric")[0]["status"] == "missing")
    badurl = good(); badurl["repo_url"] = "not a url"
    v, rows, errs = mod.verdict(badurl)
    check("unit bad repo url NO-GO", v == "NO-GO" and any("repo_url" in e for e in errs))
    nodot = good(); nodot["repo_url"] = "https://localhost/x"
    v, rows, errs = mod.verdict(nodot)
    check("unit repo url host needs dot", v == "NO-GO" and any("repo_url" in e for e in errs))
    check("unit non-object", mod.verdict([1, 2])[2] == ["request must be a JSON object"])
    # Pinned / checksum / scores / licence extension.
    v, rows, errs = mod.verdict(pinned())
    check("unit pinned GO", v == "GO" and errs == [] and rows_by(rows, "version")[0]["status"] == "ok" and rows_by(rows, "checksum")[0]["status"] == "ok" and rows_by(rows, "claimed_scores")[0]["status"] == "ok")
    for ver in ("latest", "main", "HEAD"):
        d = good(); d["version"] = ver
        v, rows, errs = mod.verdict(d)
        check("unit unpinned %s NO-GO" % ver, v == "NO-GO" and any("version" in e for e in errs) and rows_by(rows, "version")[0]["status"] == "invalid")
    d = good(); d["version_pin"] = "b" * 40
    v, rows, errs = mod.verdict(d)
    check("unit commit-sha pin GO", v == "GO" and rows_by(rows, "version")[0]["value"] == "b" * 40)
    for badsum in ("xyz", "a" * 63, "g" * 64, "sha256:short"):
        d = good(); d["checksum"] = badsum
        v, rows, errs = mod.verdict(d)
        check("unit bad checksum NO-GO %r" % badsum[:12], v == "NO-GO" and any("checksum" in e for e in errs))
    d = good(); d["checksum"] = "sha256:" + "A" * 64
    v, rows, errs = mod.verdict(d)
    check("unit sha256-prefixed checksum GO", v == "GO" and rows_by(rows, "checksum")[0]["status"] == "ok")
    for badscore in (150, -1, "not-a-number", {"acc": 101}, [{"metric": "acc", "score": "high"}]):
        d = good(); d["claimed_scores"] = badscore
        v, rows, errs = mod.verdict(d)
        check("unit bad score NO-GO %r" % (badscore,), v == "NO-GO" and any("claimed_scores" in e for e in errs))
    for okscore in (0, 100, 0.875, {"acc": 90}, [{"metric": "acc", "score": 42}]):
        d = good(); d["claimed_scores"] = okscore
        v, rows, errs = mod.verdict(d)
        check("unit ok score %r" % (okscore,), v == "GO" and rows_by(rows, "claimed_scores")[0]["status"] == "ok")
    for lic in ("MIT", "Apache-2.0", "BSD-3-Clause", "GPL-3.0"):
        d = good(); d["license"] = lic
        v, rows, errs = mod.verdict(d)
        check("unit licence %s GO" % lic, v == "GO")
    for lic in ("Proprietary", "All Rights Reserved", "NotALicence-9000", ""):
        d = good()
        if lic == "":
            del d["license"]
        else:
            d["license"] = lic
        v, rows, errs = mod.verdict(d)
        check("unit bad licence %r NO-GO" % lic, v == "NO-GO" and any("license" in e or "licence" in e for e in errs))
    # Closed-source execution risk: flagged, not executed, GO preserved unless licence itself is closed.
    d = good(); d["open_source"] = False
    v, rows, errs = mod.verdict(d)
    check("unit closed-source risk flagged GO", v == "GO" and errs == [] and rows_by(rows, "execution_risk")[0]["status"] == "risk" and mod.warnings(rows))
    d = good(); d["binary_only"] = True; d["execution_mode"] = "binary download-only"
    v, rows, errs = mod.verdict(d)
    check("unit binary-only risk flagged", rows_by(rows, "execution_risk") and rows_by(rows, "execution_risk")[0]["status"] == "risk")
    d = good(); d["license"] = "Proprietary"; d["closed_source"] = True
    v, rows, errs = mod.verdict(d)
    check("unit proprietary closed-source NO-GO+risk", v == "NO-GO" and rows_by(rows, "execution_risk")[0]["status"] == "risk")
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
        r = run([write("pinned.json", pinned())])
        check("cli pinned GO exit0", r.returncode == 0 and r.stdout.startswith("GO "))
        r = run(["--export-rows", write("pinned2.json", pinned())])
        check("cli pinned export-rows includes extension rows", r.returncode == 0 and '"field": "checksum"' in r.stdout and '"field": "version"' in r.stdout)
        d = good(); d["version"] = "latest"
        r = run([write("unpinned.json", d)])
        check("cli unpinned exit2", r.returncode == 2 and "version" in r.stdout and "pinned" in r.stdout)
        d = good(); d["checksum"] = "deadbeef"
        r = run([write("badsum.json", d)])
        check("cli bad-checksum exit2", r.returncode == 2 and "checksum" in r.stdout)
        d = good(); d["claimed_scores"] = {"acc": 150}
        r = run([write("badscore.json", d)])
        check("cli bad-score exit2", r.returncode == 2 and "claimed_scores" in r.stdout)
        d = good(); d["open_source"] = False
        r = run([write("closed.json", d)])
        check("cli closed-source WARNING GO exit0", r.returncode == 0 and r.stdout.startswith("GO ") and "WARNING" in r.stdout and "closed-source" in r.stdout and "execution_risk" in r.stdout)
        r = run(["--json", write("closed2.json", d)])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli closed-source --json warning", r.returncode == 0 and isinstance(out, dict) and out.get("warnings") and out.get("verdict") == "GO")
        d = good(); d["license"] = "Proprietary"
        r = run([write("badlic.json", d)])
        check("cli bad-licence exit2", r.returncode == 2 and "license" in r.stdout)
    r = run(["--help"])
    check("help exit0 lists flags", r.returncode == 0 and "--help" in r.stdout and "--json" in r.stdout and "--export-rows" in r.stdout and "--input" in r.stdout)
    real = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout))
    check("real flags found", {"--help", "--json", "--export-rows", "--input"} <= real)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("README commands", "python3 harness_request_checker.py --help" in readme and "python3 harness_request_checker.py --json" in readme and "python3 harness_request_checker.py --export-rows" in readme and "python3 harness_request_checker.py --input" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower() and "no network" in readme.lower())
    check("README flags match CLI", set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme)) <= real)
    check("README names discussion 55", "discussions/55" in readme)
    check("README no-execution wording", "never executed" in readme.lower() or "never execute" in readme.lower())
    goal = open(os.path.join(HERE, "GOAL.md"), encoding="utf-8").read()
    check("GOAL sections", "## Checkable goal" in goal and "## Tasks" in goal and "## Current step" in goal)
    check("GOAL mentions opp and rows", "opp-411-81" in goal and "--export-rows" in goal and "leaderboard" in goal.lower() and "GO" in goal)
    check("GOAL mentions extension checks", all(s in goal.lower() for s in ("version pin", "checksum", "licence", "claimed scores", "closed-source", "execution")))
    src = open(SCRIPT, encoding="utf-8").read()
    check("no execution primitives in checker", "os.system" not in src and "subprocess" not in src and "exec(" not in src and "eval(" not in src)
    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
