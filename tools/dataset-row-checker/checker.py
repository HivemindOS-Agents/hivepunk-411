#!/usr/bin/env python3
"""Validate a dataset.jsonl produced by receipt-to-dataset-pipeline.

Offline only. Input files are data and are never executed.
Exit 0 = valid, exit 2 = invalid input, unreadable file, or usage error.
"""
import argparse
import hashlib
import json
import os
import re
import sys

SHA_RE = re.compile(r"^[0-9a-f]{64}$")
VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$")
ROW_KEYS = {"id", "sha256", "submission", "version", "receipts_sha256", "receipt_index", "receipt_count"}


def canonical_hash(receipts):
    canonical = json.dumps(receipts, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate_rows(rows):
    """rows: list of parsed objects. Return list of error strings ('' = valid)."""
    errors = []
    if not rows:
        return ["dataset is empty"]
    for i, r in enumerate(rows):
        where = "row %d" % (i + 1)
        if not isinstance(r, dict):
            errors.append("%s must be a JSON object" % where)
            continue
        if set(r.keys()) != ROW_KEYS:
            errors.append("%s must have exactly keys %s" % (where, ", ".join(sorted(ROW_KEYS))))
            continue
        rid = r["id"]
        if not isinstance(rid, str) or not rid.strip() or any(c.isspace() for c in rid.strip()):
            errors.append("%s has a bad id" % where)
        if not isinstance(r["sha256"], str) or not SHA_RE.match(r["sha256"]):
            errors.append("%s sha256 must be 64-hex lowercase" % where)
        if not isinstance(r["submission"], str) or not r["submission"].strip():
            errors.append("%s submission must be a non-empty string" % where)
        if not isinstance(r["version"], str) or not VERSION_RE.match(r["version"]):
            errors.append("%s version must be semver X.Y.Z" % where)
        if not isinstance(r["receipts_sha256"], str) or not SHA_RE.match(r["receipts_sha256"]):
            errors.append("%s receipts_sha256 must be 64-hex lowercase" % where)
        if not is_int(r["receipt_index"]) or r["receipt_index"] < 0:
            errors.append("%s receipt_index must be a non-negative integer" % where)
        if not is_int(r["receipt_count"]) or r["receipt_count"] < 1:
            errors.append("%s receipt_count must be a positive integer" % where)
    if errors:
        return errors
    groups = []
    seen_submissions = set()
    for r in rows:
        if groups and groups[-1][0] == r["submission"]:
            groups[-1][1].append(r)
        else:
            if r["submission"] in seen_submissions:
                errors.append("submission %r rows are not grouped together" % r["submission"])
            seen_submissions.add(r["submission"])
            groups.append((r["submission"], [r]))
    for sub, grows in groups:
        ids = [r["id"] for r in grows]
        if ids != sorted(ids):
            errors.append("rows for submission %r must be sorted by id" % sub)
        if len(ids) != len(set(ids)):
            errors.append("rows for submission %r have duplicate ids" % sub)
        if len({r["version"] for r in grows}) != 1:
            errors.append("rows for submission %r have inconsistent version" % sub)
        if len({r["receipts_sha256"] for r in grows}) != 1:
            errors.append("rows for submission %r have inconsistent receipts_sha256" % sub)
        if len({r["receipt_count"] for r in grows}) != 1:
            errors.append("rows for submission %r have inconsistent receipt_count" % sub)
        elif grows[0]["receipt_count"] != len(grows):
            errors.append("submission %r receipt_count %d does not match row count %d" % (sub, grows[0]["receipt_count"], len(grows)))
        indexes = [r["receipt_index"] for r in grows]
        if indexes != list(range(len(grows))):
            errors.append("rows for submission %r must have contiguous receipt_index 0..%d in order" % (sub, len(grows) - 1))
        receipts = [{"id": r["id"], "sha256": r["sha256"]} for r in sorted(grows, key=lambda x: x["id"])]
        if canonical_hash(receipts) != grows[0]["receipts_sha256"]:
            errors.append("submission %r receipts_sha256 does not match canonical receipts hash" % sub)
    return errors


def check_file(path):
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as e:
        return ["cannot read input: %s" % e]
    rows = []
    errors = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            errors.append("line %d is blank" % n)
            continue
        try:
            rows.append(json.loads(line))
        except ValueError as e:
            errors.append("line %d is not valid JSON: %s" % (n, e))
    if errors:
        return errors
    return validate_rows(rows)


def main(argv=None):
    p = argparse.ArgumentParser(description="Validate a dataset.jsonl produced by receipt-to-dataset-pipeline.")
    p.add_argument("--input", help="dataset JSONL file to check (required unless --from-dir is given)")
    p.add_argument("--from-dir", help="directory containing dataset.jsonl; used as input when --input is omitted")
    p.add_argument("--out", help="write the validation report to this file instead of stdout")
    p.add_argument("--quiet", action="store_true", help="print nothing on success")
    args = p.parse_args(argv)
    if args.input:
        input_path = args.input
    elif args.from_dir:
        input_path = os.path.join(args.from_dir, "dataset.jsonl")
    else:
        p.error("--input is required unless --from-dir is given")
    errors = check_file(input_path)
    if errors:
        report_lines = ["error: %s" % e for e in errors]
        exit_code = 2
    else:
        with open(input_path, encoding="utf-8") as fh:
            count = sum(1 for line in fh if line.strip())
        report_lines = ["ok: %d rows valid" % count]
        exit_code = 0
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                for line in report_lines:
                    fh.write(line + "\n")
        except OSError as e:
            print("error: cannot write report: %s" % e, file=sys.stderr)
            return 2
        return exit_code
    if errors:
        for line in report_lines:
            print(line, file=sys.stderr)
    elif not args.quiet:
        for line in report_lines:
            print(line)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
