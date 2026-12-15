#!/usr/bin/env python3
"""Self-test for receipt_stats.py. Run alone: python3 self_test.py (no network)."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "receipt_stats.py")
FAILURES = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        FAILURES.append(name)


def run(args):
    return subprocess.run([sys.executable, SCRIPT] + args, cwd=HERE, capture_output=True, text=True)


def good_receipt():
    return {
        "thesis": "Example thesis.",
        "claims": [
            {"claim": "X is true.", "label": "FACT", "source": "https://example.invalid/x"},
            {"claim": "Y is true.", "label": "FACT", "source_url": "https://example.invalid/y"},
            {"claim": "Z follows.", "label": "DERIVED"},
            {"claim": "W unknown.", "label": "UNKNOWN"},
        ],
        "risks": [], "unknowns": [],
        "changeMind": "a dated source showing not-X",
        "decidedBy": "agent",
    }


def second_receipt():
    return {"claims": [
        {"claim": "A follows.", "label": "DERIVED"},
        {"claim": "B unknown.", "label": "UNKNOWN"},
        {"claim": "C unknown.", "label": "UNKNOWN"},
    ]}


def main():
    sys.path.insert(0, HERE)
    import receipt_stats as mod
    counts, sourced, errors = mod.stats_for_data(good_receipt())
    check("unit good counts", counts == {"FACT": 2, "DERIVED": 1, "UNKNOWN": 1} and sourced == 2 and errors == [])
    alt = {"claims": [{"label": "FACT", "url": "http://example.invalid/a"}]}
    counts, sourced, errors = mod.stats_for_data(alt)
    check("unit url key + http", counts == {"FACT": 1, "DERIVED": 0, "UNKNOWN": 0} and sourced == 1 and errors == [])
    counts, sourced, errors = mod.stats_for_data({"claims": []})
    check("unit empty claims", counts == {"FACT": 0, "DERIVED": 0, "UNKNOWN": 0} and sourced == 0 and errors == [])
    counts, sourced, errors = mod.stats_for_data({"claims": [{"label": "GUESS"}]})
    check("unit bad label", counts == {"FACT": 0, "DERIVED": 0, "UNKNOWN": 0} and any("label" in e for e in errors))
    counts, sourced, errors = mod.stats_for_data({"claims": [{"label": "FACT"}]})
    check("unit missing source counted not sourced", counts["FACT"] == 1 and sourced == 0 and any("source URL" in e for e in errors))
    counts, sourced, errors = mod.stats_for_data({"claims": [{"label": "FACT", "source": "not a url"}]})
    check("unit bad url shape", sourced == 0 and any("source URL" in e for e in errors))
    check("unit non-object", mod.stats_for_data([1])[2] == ["receipt must be a JSON object"])
    check("unit claims-not-list", mod.stats_for_data({"claims": "x"})[2] == ["claims must be a list"])
    check("unit claim-not-object", mod.stats_for_data({"claims": ["x"]})[2] != [])
    with tempfile.TemporaryDirectory() as tmp:
        def write(name, obj):
            path = os.path.join(tmp, name)
            with open(path, "w", encoding="utf-8") as fh:
                if isinstance(obj, str):
                    fh.write(obj)
                else:
                    json.dump(obj, fh)
            return path
        good = write("2026-12-15-good.json", good_receipt())
        r = run([good])
        check("cli good exit0 text counts", r.returncode == 0 and "FACT: 2 (with source URL: 2)" in r.stdout and "DERIVED: 1" in r.stdout and "UNKNOWN: 1" in r.stdout and "total: 4" in r.stdout and "files: 1" in r.stdout)
        r = run(["--json", good])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli good --json exit0", r.returncode == 0 and isinstance(out, dict) and out.get("ok") is True and out.get("counts") == {"FACT": 2, "DERIVED": 1, "UNKNOWN": 1} and out.get("fact_with_source") == 2 and out.get("total") == 4 and out.get("errors") == [])
        check("cli good --json per-file", isinstance(out, dict) and len(out.get("files", [])) == 1 and out["files"][0].get("counts", {}).get("FACT") == 2 and out["files"][0].get("fact_with_source") == 2)
        # multi-file aggregation
        second = write("2026-12-15-second.json", second_receipt())
        r = run([good, second])
        check("cli multi-file exit0 aggregated", r.returncode == 0 and "FACT: 2 (with source URL: 2)" in r.stdout and "DERIVED: 2" in r.stdout and "UNKNOWN: 3" in r.stdout and "total: 7" in r.stdout and "files: 2" in r.stdout)
        r = run(["--json", good, second])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli multi-file --json", r.returncode == 0 and isinstance(out, dict) and out.get("counts") == {"FACT": 2, "DERIVED": 2, "UNKNOWN": 3} and len(out.get("files", [])) == 2)
        # bad label
        bl = good_receipt(); bl["claims"][2]["label"] = "MAYBE"
        r = run([write("bad-label.json", bl)])
        check("cli bad-label exit2", r.returncode == 2 and "label" in r.stdout and "DERIVED: 0" in r.stdout)
        r = run(["--json", write("bad-label2.json", bl)])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli bad-label --json exit2 ok false", r.returncode == 2 and isinstance(out, dict) and out.get("ok") is False and any("label" in e for e in out.get("errors", [])))
        # FACT with no source
        ms = {"claims": [{"claim": "X.", "label": "FACT"}, {"claim": "Y.", "label": "DERIVED"}]}
        r = run([write("missing-source.json", ms)])
        check("cli missing-source exit2 counted unsourced", r.returncode == 2 and "FACT: 1 (with source URL: 0)" in r.stdout and "source URL" in r.stdout)
        r = run(["--json", write("missing-source2.json", ms)])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli missing-source --json exit2", r.returncode == 2 and isinstance(out, dict) and out.get("ok") is False and out.get("fact_with_source") == 0 and out.get("counts", {}).get("FACT") == 1)
        # one bad file among good files still exits 2, totals from readable files
        r = run([good, write("missing-source3.json", ms)])
        check("cli mixed good+bad exit2", r.returncode == 2 and "FACT: 3 (with source URL: 2)" in r.stdout and "DERIVED: 2" in r.stdout)
        # bad JSON and unreadable input
        r = run([write("broken.json", "{no")])
        check("cli bad json exit2", r.returncode == 2 and "invalid JSON" in r.stdout and "FACT: 0" in r.stdout)
        r = run(["--json", write("broken2.json", "{no")])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli bad json --json exit2", r.returncode == 2 and isinstance(out, dict) and out.get("ok") is False and any("invalid JSON" in e for e in out.get("errors", [])))
        r = run([os.path.join(tmp, "absent.json")])
        check("cli missing file exit2", r.returncode == 2 and "cannot read" in r.stdout)
        r = run([])
        check("cli no file exit2", r.returncode == 2)
    r = run(["--help"])
    check("help exit0 lists flags", r.returncode == 0 and "--help" in r.stdout and "--json" in r.stdout)
    real = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout))
    check("real flags found", {"--help", "--json"} <= real)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("README commands", "python3 receipt_stats.py --help" in readme and "python3 receipt_stats.py --json" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower() and "no network" in readme.lower())
    check("README flags match CLI", set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme)) <= real)
    goal = open(os.path.join(HERE, "GOAL.md"), encoding="utf-8").read()
    check("GOAL sections", "## Checkable goal" in goal and "## Tasks" in goal and "## Current step" in goal)
    check("GOAL mentions exit 2 conditions", "bad label" in goal and "FACT" in goal and "source URL" in goal)
    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
