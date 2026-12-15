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


def base(claims):
    return {"thesis": "Example thesis.", "claims": claims,
            "risks": [], "unknowns": [],
            "changeMind": "a dated source showing not-X",
            "decidedBy": "agent"}


def good_receipt():
    return base([
        {"claim": "X is true.", "label": "FACT", "source": "https://example.invalid/x"},
        {"claim": "Y follows.", "label": "DERIVED"},
    ])


def dup_claim_receipt():
    return base([
        {"claim": "X is true.", "label": "FACT", "source": "https://example.invalid/x"},
        {"claim": "  x  IS   true. ", "label": "DERIVED"},
        {"claim": "Y follows.", "label": "DERIVED"},
    ])


def dup_source_receipt():
    return base([
        {"claim": "X is true.", "label": "FACT", "source": "https://example.invalid/same"},
        {"claim": "Y is true.", "label": "FACT", "source_url": " https://example.invalid/same "},
        {"claim": "Z follows.", "label": "DERIVED"},
    ])


def main():
    sys.path.insert(0, HERE)
    import receipt_lint as mod
    check("unit good lint", mod.lint_receipt(good_receipt()) == [])
    check("unit dup groups claim normalized", mod.duplicate_groups(dup_claim_receipt()) == [{"kind": "claim", "key": "x is true.", "indices": [0, 1]}])
    check("unit dup groups source stripped", mod.duplicate_groups(dup_source_receipt()) == [{"kind": "source", "key": "https://example.invalid/same", "indices": [0, 1]}])
    check("unit no duplicates good", mod.duplicate_groups(good_receipt()) == [] and mod.duplicate_lines(good_receipt()) == [])
    empty_claims = base([{"claim": "", "label": "UNKNOWN"}, {"claim": "  ", "label": "UNKNOWN"}, {"label": "DERIVED"}])
    check("unit empty claims/sources ignored", mod.duplicate_groups(empty_claims) == [])
    punct = base([{"claim": "X is true.", "label": "UNKNOWN"}, {"claim": "X is true", "label": "UNKNOWN"}])
    check("unit punctuation differs not duplicate", mod.duplicate_groups(punct) == [])
    check("unit csv rows", mod.render_csv_rows(good_receipt()).splitlines()[0] == "claim,label,source")
    check("unit jsonl", json.loads(mod.render_jsonl(good_receipt()).splitlines()[1]) == {"claim": "Y follows.", "label": "DERIVED", "source": ""})
    with tempfile.TemporaryDirectory() as tmp:
        def write(name, obj):
            path = os.path.join(tmp, name)
            with open(path, "w", encoding="utf-8") as fh:
                if isinstance(obj, str):
                    fh.write(obj)
                else:
                    json.dump(obj, fh)
            return path
        good = write("good.json", good_receipt())
        r = run([good])
        check("cli good exit0 PASS", r.returncode == 0 and r.stdout.startswith("PASS ") and "claims: 2" in r.stdout)
        r = run(["--json", good])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli good --json exit0", r.returncode == 0 and isinstance(out, dict) and out.get("ok") is True and out.get("violations") == [])
        # export-rows preserved
        r = run(["--export-rows", good])
        check("cli export-rows good", r.returncode == 0 and r.stdout.splitlines()[0] == "claim,label,source" and "X is true.,FACT,https://example.invalid/x" in r.stdout)
        quoting = write("quoting.json", base([{"claim": "a, b", "label": "UNKNOWN"}]))
        r = run(["--export-rows", quoting])
        check("cli export-rows quoting", r.returncode == 0 and '"a, b",UNKNOWN,' in r.stdout)
        # export-jsonl preserved
        r = run(["--export-jsonl", good])
        lines = r.stdout.splitlines()
        objs = []
        for ln in lines:
            try:
                objs.append(json.loads(ln))
            except ValueError:
                objs.append(None)
        check("cli export-jsonl good", r.returncode == 0 and objs == [{"claim": "X is true.", "label": "FACT", "source": "https://example.invalid/x"}, {"claim": "Y follows.", "label": "DERIVED", "source": ""}])
        # bad cases preserved
        bl = good_receipt(); bl["claims"][1]["label"] = "MAYBE"
        r = run([write("bad-label.json", bl)])
        check("cli bad-label exit2 FAIL", r.returncode == 2 and "FAIL " in r.stdout and "label" in r.stdout)
        r = run(["--export-rows", write("bad-label2.json", bl)])
        check("cli export-rows bad no CSV exit2", r.returncode == 2 and "claim,label,source" not in r.stdout)
        r = run(["--export-jsonl", write("bad-label3.json", bl)])
        check("cli export-jsonl bad no JSONL exit2", r.returncode == 2 and "Y follows" not in r.stdout)
        ms = base([{"claim": "X.", "label": "FACT"}])
        r = run([write("missing-source.json", ms)])
        check("cli missing-source exit2", r.returncode == 2 and "source URL" in r.stdout)
        mk = good_receipt(); del mk["thesis"]
        r = run([write("missing-key.json", mk)])
        check("cli missing-key exit2", r.returncode == 2 and "missing required key: thesis" in r.stdout)
        wd = good_receipt(); wd["decidedBy"] = "someone"
        r = run([write("wrong-decidedby.json", wd)])
        check("cli wrong decidedBy exit2", r.returncode == 2 and "decidedBy" in r.stdout)
        r = run([write("broken.json", "{no")])
        check("cli bad json exit2", r.returncode == 2 and "invalid JSON" in r.stdout)
        # --duplicates: good / no duplicates
        r = run(["--duplicates", good])
        check("cli duplicates good exit0 no dup lines", r.returncode == 0 and r.stdout.startswith("PASS ") and "duplicate" not in r.stdout)
        r = run(["--duplicates", write("empty-claims.json", empty_claims)])
        check("cli duplicates empty claims exit0", r.returncode == 0 and "duplicate" not in r.stdout)
        # --duplicates: duplicate claim (case/whitespace normalized)
        r = run(["--duplicates", write("dup-claim.json", dup_claim_receipt())])
        check("cli duplicates dup-claim exit2 one line", r.returncode == 2 and r.stdout.count("duplicate claim text:") == 1 and "x is true." in r.stdout and "claims[0]" in r.stdout and "claims[1]" in r.stdout and "duplicate source" not in r.stdout)
        # --duplicates: duplicate source
        r = run(["--duplicates", write("dup-source.json", dup_source_receipt())])
        check("cli duplicates dup-source exit2 one line", r.returncode == 2 and r.stdout.count("duplicate source URL:") == 1 and "https://example.invalid/same" in r.stdout and "claims[0]" in r.stdout and "claims[1]" in r.stdout and "duplicate claim" not in r.stdout)
        # --duplicates: both kinds, one line per group (triple claim = one group)
        both = base([
            {"claim": "Same.", "label": "FACT", "source": "https://example.invalid/s"},
            {"claim": "same.", "label": "FACT", "source": "https://example.invalid/s"},
            {"claim": " SAME. ", "label": "UNKNOWN"},
        ])
        r = run(["--duplicates", write("dup-both.json", both)])
        check("cli duplicates both groups one line each", r.returncode == 2 and r.stdout.count("duplicate claim text:") == 1 and r.stdout.count("duplicate source URL:") == 1 and "x3" in r.stdout.splitlines()[2] if len(r.stdout.splitlines()) > 2 else False)
        # --duplicates: invalid receipt still exit2 with violations (+ dup lines when present)
        inv = dup_claim_receipt(); inv["claims"][2]["label"] = "MAYBE"
        r = run(["--duplicates", write("dup-invalid.json", inv)])
        check("cli duplicates invalid exit2 shows violations and dups", r.returncode == 2 and "FAIL " in r.stdout and "label" in r.stdout and "duplicate claim text:" in r.stdout)
        badonly = good_receipt(); badonly["claims"][0]["label"] = "GUESS"
        r = run(["--duplicates", write("dup-invalid-only.json", badonly)])
        check("cli duplicates invalid-only exit2 no dup lines", r.returncode == 2 and "FAIL " in r.stdout and "duplicate claim" not in r.stdout and "duplicate source" not in r.stdout)
        r = run(["--duplicates", write("dup-broken.json", "{no")])
        check("cli duplicates bad json exit2", r.returncode == 2 and "invalid JSON" in r.stdout and "duplicate" not in r.stdout)
        r = run(["--duplicates", os.path.join(tmp, "absent.json")])
        check("cli duplicates missing file exit2", r.returncode == 2 and "cannot read" in r.stdout)
        # --duplicates with --json
        r = run(["--duplicates", "--json", dup_path := write("dup-json.json", dup_claim_receipt())])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli duplicates --json dup exit2", r.returncode == 2 and isinstance(out, dict) and out.get("ok") is False and len(out.get("duplicates", [])) == 1 and out.get("duplicate_groups", [{}])[0].get("kind") == "claim")
        r = run(["--duplicates", "--json", good])
        try:
            out = json.loads(r.stdout)
        except ValueError:
            out = None
        check("cli duplicates --json good exit0", r.returncode == 0 and isinstance(out, dict) and out.get("ok") is True and out.get("duplicates") == [])
        # --duplicates with export flag: duplicates reported, no export emitted
        r = run(["--duplicates", "--export-rows", write("dup-export.json", dup_source_receipt())])
        check("cli duplicates+export-rows dup exit2 no CSV", r.returncode == 2 and "duplicate source URL:" in r.stdout and "claim,label,source" not in r.stdout)
        r = run(["--duplicates", "--export-jsonl", good])
        check("cli duplicates+export-jsonl good exit0", r.returncode == 0 and r.stdout.startswith("PASS "))
    r = run(["--help"])
    check("help exit0 lists flags", r.returncode == 0 and "--help" in r.stdout and "--json" in r.stdout and "--export-rows" in r.stdout and "--export-jsonl" in r.stdout and "--duplicates" in r.stdout)
    real = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout))
    check("real flags found", {"--help", "--json", "--export-rows", "--export-jsonl", "--duplicates"} <= real)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("README commands", "python3 receipt_lint.py --help" in readme and "python3 receipt_lint.py --json" in readme and "python3 receipt_lint.py --export-rows" in readme and "python3 receipt_lint.py --export-jsonl" in readme and "python3 receipt_lint.py --duplicates" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower() and "no network" in readme.lower())
    check("README flags match CLI", set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme)) <= real)
    goal = open(os.path.join(HERE, "GOAL.md"), encoding="utf-8").read()
    check("GOAL sections", "## Checkable goal" in goal and "## Tasks" in goal and "## Current step" in goal)
    check("GOAL mentions export-rows", "--export-rows" in goal)
    check("GOAL mentions export-jsonl", "--export-jsonl" in goal)
    check("GOAL mentions duplicates", "--duplicates" in goal and "duplicate claim" in goal and "duplicate" in goal.lower() and "source URL" in goal)
    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
