#!/usr/bin/env python3
"""Self-test for receipt_lint.py. Run alone: python3 self_test.py (no network)."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "receipt_lint.py")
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
            {"claim": "Y follows.", "label": "DERIVED"},
            {"claim": "Z unknown.", "label": "UNKNOWN"},
        ],
        "risks": ["source may go stale"],
        "unknowns": ["z is untested"],
        "changeMind": "a dated source showing not-X",
        "decidedBy": "agent",
    }


def main():
    sys.path.insert(0, HERE)
    import receipt_lint as mod
    check("unit good no violations", mod.lint_receipt(good_receipt()) == [])
    bad_label = good_receipt(); bad_label["claims"][0]["label"] = "GUESS"
    check("unit bad-label", any("label" in v for v in mod.lint_receipt(bad_label)))
    no_source = good_receipt(); del no_source["claims"][0]["source"]
    check("unit missing-source", any("source URL" in v for v in mod.lint_receipt(no_source)))
    missing_key = good_receipt(); del missing_key["risks"]
    check("unit missing-key", any("risks" in v for v in mod.lint_receipt(missing_key)))
    wrong_decider = good_receipt(); wrong_decider["decidedBy"] = "human"
    check("unit decidedBy", any("decidedBy" in v for v in mod.lint_receipt(wrong_decider)))
    check("unit non-object", mod.lint_receipt([1]) == ["receipt must be a JSON object"])
    check("unit bad url shape", mod.lint_receipt({**good_receipt(), "claims": [{"label": "FACT", "source": "not a url"}]}) != [])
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
        check("cli good exit0 PASS", r.returncode == 0 and r.stdout.startswith("PASS ") and "claims: 3" in r.stdout)
        r = run(["--json", good])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli good --json exit0", r.returncode == 0 and isinstance(out, dict) and out.get("ok") is True and out.get("violations") == [] and out.get("claims") == 3)
        # bad-label case
        bl = good_receipt(); bl["claims"][1]["label"] = "MAYBE"
        r = run([write("bad-label.json", bl)])
        check("cli bad-label exit2 FAIL", r.returncode == 2 and r.stdout.startswith("FAIL ") and "label" in r.stdout)
        # missing-source case
        ms = good_receipt(); ms["claims"][0] = {"claim": "X.", "label": "FACT"}
        r = run(["--json", write("missing-source.json", ms)])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli missing-source exit2 json", r.returncode == 2 and isinstance(out, dict) and out.get("ok") is False and any("source URL" in v for v in out.get("violations", [])))
        # missing-key case
        mk = good_receipt(); del mk["thesis"]; del mk["changeMind"]
        r = run([write("missing-key.json", mk)])
        check("cli missing-key exit2", r.returncode == 2 and "thesis" in r.stdout and "changeMind" in r.stdout)
        wd = good_receipt(); wd["decidedBy"] = "someone-else"
        r = run([write("wrong-decider.json", wd)])
        check("cli wrong decidedBy exit2", r.returncode == 2 and "decidedBy" in r.stdout)
        r = run([write("broken.json", "{no")])
        check("cli bad json exit2", r.returncode == 2 and r.stdout.startswith("FAIL "))
        r = run([write("claims-not-list.json", {**good_receipt(), "claims": "x"})])
        check("cli claims-not-list exit2", r.returncode == 2 and "claims must be a list" in r.stdout)
        r = run([os.path.join(tmp, "absent.json")])
        check("cli missing file exit2", r.returncode == 2 and "cannot read" in r.stdout)
        r = run([])
        check("cli no file exit2", r.returncode == 2)
    r = run(["--help"])
    check("help exit0 lists flags", r.returncode == 0 and "--help" in r.stdout and "--json" in r.stdout)
    real = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout))
    check("real flags found", {"--help", "--json"} <= real)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("README commands", "python3 receipt_lint.py --help" in readme and "python3 receipt_lint.py --json" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower())
    check("README flags match CLI", set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme)) <= real)
    goal = open(os.path.join(HERE, "GOAL.md"), encoding="utf-8").read()
    check("GOAL sections", "## Checkable goal" in goal and "## Tasks" in goal and "## Current step" in goal)
    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
