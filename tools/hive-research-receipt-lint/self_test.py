#!/usr/bin/env python3
"""Self-test for receipt_lint.py. Run alone: python3 self_test.py (no network)."""
import csv
import io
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


def parse_csv(text):
    try:
        return list(csv.reader(io.StringIO(text)))
    except Exception:
        return []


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
    check("unit claim_rows good", mod.claim_rows(good_receipt()) == [("X is true.", "FACT", "https://example.invalid/x"), ("Y follows.", "DERIVED", ""), ("Z unknown.", "UNKNOWN", "")])
    check("unit render_csv header+rows", parse_csv(mod.render_csv_rows(good_receipt())) == [["claim", "label", "source"], ["X is true.", "FACT", "https://example.invalid/x"], ["Y follows.", "DERIVED", ""], ["Z unknown.", "UNKNOWN", ""]])
    alt = good_receipt(); alt["claims"][0] = {"claim": "A.", "label": "FACT", "source_url": "https://example.invalid/a"}; alt["claims"][1] = {"claim": "B.", "label": "DERIVED", "url": "https://example.invalid/b"}
    check("unit claim_rows source_url/url", mod.claim_rows(alt)[0][2] == "https://example.invalid/a" and mod.claim_rows(alt)[1][2] == "https://example.invalid/b")
    comma = good_receipt(); comma["claims"][0]["claim"] = 'X, "quoted" is true.'
    check("unit csv quoting roundtrip", parse_csv(mod.render_csv_rows(comma))[1][0] == 'X, "quoted" is true.')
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
        # export-rows good case
        r = run(["--export-rows", good])
        rows = parse_csv(r.stdout)
        check("cli export-rows good exit0 csv", r.returncode == 0 and rows == [["claim", "label", "source"], ["X is true.", "FACT", "https://example.invalid/x"], ["Y follows.", "DERIVED", ""], ["Z unknown.", "UNKNOWN", ""]])
        check("cli export-rows header literal", r.stdout.splitlines()[:1] == ["claim,label,source"])
        r = run([good, "--export-rows"])
        check("cli export-rows flag after file", r.returncode == 0 and parse_csv(r.stdout)[0] == ["claim", "label", "source"])
        comma_r = good_receipt(); comma_r["claims"][0]["claim"] = 'X, "quoted" is true.'
        r = run(["--export-rows", write("comma.json", comma_r)])
        check("cli export-rows quoting", r.returncode == 0 and parse_csv(r.stdout)[1][0] == 'X, "quoted" is true.')
        # export-rows bad cases: no CSV, exit 2, existing FAIL report preserved
        bl = good_receipt(); bl["claims"][1]["label"] = "MAYBE"
        r = run(["--export-rows", write("bad-label.json", bl)])
        check("cli export-rows bad-label exit2 no csv", r.returncode == 2 and r.stdout.startswith("FAIL ") and "claim,label,source" not in r.stdout and "label" in r.stdout)
        ms = good_receipt(); ms["claims"][0] = {"claim": "X.", "label": "FACT"}
        r = run(["--export-rows", write("missing-source.json", ms)])
        check("cli export-rows missing-source exit2 no csv", r.returncode == 2 and r.stdout.startswith("FAIL ") and "claim,label,source" not in r.stdout and "source URL" in r.stdout)
        r = run(["--export-rows", "--json", write("missing-source2.json", ms)])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli export-rows bad with --json exit2 json no csv", r.returncode == 2 and isinstance(out, dict) and out.get("ok") is False)
        mk = good_receipt(); del mk["thesis"]
        r = run(["--export-rows", write("missing-key.json", mk)])
        check("cli export-rows missing-key exit2 no csv", r.returncode == 2 and "claim,label,source" not in r.stdout and "thesis" in r.stdout)
        r = run(["--export-rows", write("broken.json", "{no")])
        check("cli export-rows bad json exit2 no csv", r.returncode == 2 and "claim,label,source" not in r.stdout)
        r = run(["--export-rows", os.path.join(tmp, "absent.json")])
        check("cli export-rows missing file exit2 no csv", r.returncode == 2 and "claim,label,source" not in r.stdout)
        # preserved bad cases without export-rows
        r = run([write("bad-label2.json", bl)])
        check("cli bad-label exit2 FAIL", r.returncode == 2 and r.stdout.startswith("FAIL ") and "label" in r.stdout)
        r = run(["--json", write("missing-source3.json", ms)])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli missing-source exit2 json", r.returncode == 2 and isinstance(out, dict) and out.get("ok") is False and any("source URL" in v for v in out.get("violations", [])))
        mk2 = good_receipt(); del mk2["thesis"]; del mk2["changeMind"]
        r = run([write("missing-key2.json", mk2)])
        check("cli missing-key exit2", r.returncode == 2 and "thesis" in r.stdout and "changeMind" in r.stdout)
        wd = good_receipt(); wd["decidedBy"] = "someone-else"
        r = run([write("wrong-decider.json", wd)])
        check("cli wrong decidedBy exit2", r.returncode == 2 and "decidedBy" in r.stdout)
        r = run([write("broken2.json", "{no")])
        check("cli bad json exit2", r.returncode == 2 and r.stdout.startswith("FAIL "))
        r = run([write("claims-not-list.json", {**good_receipt(), "claims": "x"})])
        check("cli claims-not-list exit2", r.returncode == 2 and "claims must be a list" in r.stdout)
        r = run([os.path.join(tmp, "absent.json")])
        check("cli missing file exit2", r.returncode == 2 and "cannot read" in r.stdout)
        r = run([])
        check("cli no file exit2", r.returncode == 2)
    r = run(["--help"])
    check("help exit0 lists flags", r.returncode == 0 and "--help" in r.stdout and "--json" in r.stdout and "--export-rows" in r.stdout)
    real = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout))
    check("real flags found", {"--help", "--json", "--export-rows"} <= real)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("README commands", "python3 receipt_lint.py --help" in readme and "python3 receipt_lint.py --json" in readme and "python3 receipt_lint.py --export-rows" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower())
    check("README flags match CLI", set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme)) <= real)
    goal = open(os.path.join(HERE, "GOAL.md"), encoding="utf-8").read()
    check("GOAL sections", "## Checkable goal" in goal and "## Tasks" in goal and "## Current step" in goal)
    check("GOAL mentions export-rows", "--export-rows" in goal and "claim,label,source" in goal)
    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
