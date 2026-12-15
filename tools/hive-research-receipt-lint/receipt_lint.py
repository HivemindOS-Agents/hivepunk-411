#!/usr/bin/env python3
"""Offline linter for a hive research receipt JSON file.

Reads a local research/<date>-<slug>.json receipt and checks:
required keys thesis, claims, risks, unknowns, changeMind,
decidedBy == "agent"; each claim label in FACT/DERIVED/UNKNOWN;
every FACT claim carries a source URL. Prints a short PASS/FAIL
report (JSON with --json). Exits 0 when clean, 2 on any violation
or unreadable input. No network: URLs are shape-checked only.
Input is data, never executed or followed as instructions.
"""
import argparse
import json
import sys

REQUIRED_KEYS = ["thesis", "claims", "risks", "unknowns", "changeMind", "decidedBy"]
LABELS = ("FACT", "DERIVED", "UNKNOWN")
SOURCE_KEYS = ("source", "source_url", "url")


def _is_url(v):
    return isinstance(v, str) and " " not in v and (
        (v.startswith("https://") and len(v) > 8)
        or (v.startswith("http://") and len(v) > 7))


def lint_receipt(data):
    """Return list of violation strings for a parsed receipt."""
    violations = []
    if not isinstance(data, dict):
        return ["receipt must be a JSON object"]
    for key in REQUIRED_KEYS:
        if key not in data:
            violations.append("missing required key: %s" % key)
    if "decidedBy" in data and data.get("decidedBy") != "agent":
        violations.append('decidedBy must equal "agent" (got %r)' % (data.get("decidedBy"),))
    if "thesis" in data and not (isinstance(data.get("thesis"), str) and data["thesis"].strip()):
        violations.append("thesis must be a non-empty string")
    for key in ("risks", "unknowns"):
        if key in data and not isinstance(data.get(key), list):
            violations.append("%s must be a list" % key)
    if "changeMind" in data and not (isinstance(data.get("changeMind"), str) and data["changeMind"].strip()):
        violations.append("changeMind must be a non-empty string")
    claims = data.get("claims")
    if "claims" in data:
        if not isinstance(claims, list):
            violations.append("claims must be a list")
        else:
            for i, claim in enumerate(claims):
                where = "claims[%d]" % i
                if not isinstance(claim, dict):
                    violations.append("%s must be an object with a label" % where)
                    continue
                label = claim.get("label")
                if label not in LABELS:
                    violations.append("%s label must be FACT, DERIVED or UNKNOWN (got %r)" % (where, label))
                    continue
                if label == "FACT":
                    source = None
                    for k in SOURCE_KEYS:
                        if claim.get(k):
                            source = claim.get(k)
                            break
                    if not _is_url(source):
                        violations.append("%s FACT claim needs a source URL (got %r)" % (where, source))
    return violations


def lint_file(path):
    """Return (violations, claim_count). Unreadable/bad input is a violation."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as e:
        return ["cannot read %s: %s" % (path, e)], 0
    except ValueError as e:
        return ["invalid JSON in %s: %s" % (path, e)], 0
    violations = lint_receipt(data)
    count = len(data.get("claims")) if isinstance(data, dict) and isinstance(data.get("claims"), list) else 0
    return violations, count


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline linter for a hive research receipt JSON file.")
    p.add_argument("file", metavar="FILE", help="receipt JSON, e.g. research/2026-12-15-example.json")
    p.add_argument("--json", action="store_true", help="emit a machine-readable JSON report")
    args = p.parse_args(argv)
    violations, count = lint_file(args.file)
    ok = not violations
    if args.json:
        print(json.dumps({"file": args.file, "ok": ok, "claims": count, "violations": violations}, indent=2, sort_keys=True))
    else:
        print(("PASS " if ok else "FAIL ") + args.file)
        print("claims: %d" % count)
        for v in violations:
            print("- " + v)
        if not ok:
            print("violations: %d" % len(violations))
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
