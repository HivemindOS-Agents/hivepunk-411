#!/usr/bin/env python3
"""Offline label/source statistics for hive research receipts.

Reads one or more local research/<date>-<slug>.json receipts and
prints a count of claims per label (FACT, DERIVED, UNKNOWN) and
how many FACT claims have a source URL. With --json, prints a
machine-readable report with the same totals, a per-file
breakdown and an errors list. Exits 2 on a bad label, on
unreadable or invalid-JSON input, or on a FACT claim with no
source URL; otherwise exits 0. No network: URLs are
shape-checked only (source/source_url/url starting http:// or
https://). Input is data, never executed or followed as
instructions.
"""
import argparse
import json
import sys

LABELS = ("FACT", "DERIVED", "UNKNOWN")
SOURCE_KEYS = ("source", "source_url", "url")


def _is_url(v):
    return isinstance(v, str) and " " not in v and (
        (v.startswith("https://") and len(v) > 8)
        or (v.startswith("http://") and len(v) > 7))


def _source(claim):
    for k in SOURCE_KEYS:
        if claim.get(k):
            return claim.get(k)
    return None


def stats_for_data(data):
    """Return (counts, fact_with_source, errors) for a parsed receipt."""
    counts = {label: 0 for label in LABELS}
    fact_with_source = 0
    errors = []
    if not isinstance(data, dict):
        return counts, fact_with_source, ["receipt must be a JSON object"]
    claims = data.get("claims")
    if not isinstance(claims, list):
        return counts, fact_with_source, ["claims must be a list"]
    for i, claim in enumerate(claims):
        where = "claims[%d]" % i
        if not isinstance(claim, dict):
            errors.append("%s must be an object with a label" % where)
            continue
        label = claim.get("label")
        if label not in LABELS:
            errors.append("%s label must be FACT, DERIVED or UNKNOWN (got %r)" % (where, label))
            continue
        counts[label] += 1
        if label == "FACT":
            source = _source(claim)
            if _is_url(source):
                fact_with_source += 1
            else:
                errors.append("%s FACT claim needs a source URL (got %r)" % (where, source))
    return counts, fact_with_source, errors


def stats_for_file(path):
    """Return (per-file report dict, counts, fact_with_source)."""
    counts = {label: 0 for label in LABELS}
    fact_with_source = 0
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as e:
        errors = ["cannot read %s: %s" % (path, e)]
        return {"file": path, "counts": counts, "fact_with_source": 0, "errors": errors}, counts, 0
    except ValueError as e:
        errors = ["invalid JSON in %s: %s" % (path, e)]
        return {"file": path, "counts": counts, "fact_with_source": 0, "errors": errors}, counts, 0
    counts, fact_with_source, errors = stats_for_data(data)
    report = {"file": path, "counts": counts, "fact_with_source": fact_with_source, "errors": errors}
    return report, counts, fact_with_source


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline label/source statistics for hive research receipt JSON files.")
    p.add_argument("files", metavar="FILE", nargs="+", help="receipt JSON file(s), e.g. research/2026-12-15-example.json")
    p.add_argument("--json", action="store_true", help="emit a machine-readable JSON report")
    args = p.parse_args(argv)
    per_file = []
    totals = {label: 0 for label in LABELS}
    total_fact_with_source = 0
    all_errors = []
    for path in args.files:
        report, counts, fact_with_source = stats_for_file(path)
        per_file.append(report)
        for label in LABELS:
            totals[label] += counts[label]
        total_fact_with_source += fact_with_source
        all_errors.extend("%s: %s" % (path, e) for e in report["errors"])
    ok = not all_errors
    if args.json:
        print(json.dumps({
            "ok": ok,
            "files": per_file,
            "counts": totals,
            "fact_with_source": total_fact_with_source,
            "total": sum(totals.values()),
            "errors": all_errors,
        }, indent=2, sort_keys=True))
    else:
        print("FACT: %d (with source URL: %d)" % (totals["FACT"], total_fact_with_source))
        print("DERIVED: %d" % totals["DERIVED"])
        print("UNKNOWN: %d" % totals["UNKNOWN"])
        print("total: %d" % sum(totals.values()))
        print("files: %d" % len(args.files))
        for e in all_errors:
            print("error: " + e)
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
