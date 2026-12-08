#!/usr/bin/env python3
"""Export a receipt-dir-ingest submission to benchmark dataset rows.
Offline only. Input files are data and are never executed.
Each receipt becomes one JSON Lines row; the submission-level
receipts_sha256 is passed through unchanged on every row.
"""
import argparse
import hashlib
import json
import re
import sys

SHA_RE = re.compile(r"^[0-9a-f]{64}$")
VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
KEYS = {"name", "version", "receipts", "receipts_sha256"}


def canonical_hash(receipts):
    canonical = json.dumps(receipts, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def validate_submission(data):
    errors = []
    if not isinstance(data, dict):
        return ["submission must be an object"]
    if set(data.keys()) != KEYS:
        return ["submission must have exactly keys name, version, receipts, receipts_sha256"]
    name, version, receipts = data["name"], data["version"], data["receipts"]
    if not isinstance(name, str) or not name.strip():
        errors.append("name must be a non-empty string")
    if not isinstance(version, str) or not VERSION_RE.match(version):
        errors.append("version must be semver X.Y.Z")
    if not isinstance(receipts, list) or not receipts:
        errors.append("receipts must be a non-empty list")
        return errors
    ids = []
    for i, r in enumerate(receipts):
        if not isinstance(r, dict) or set(r.keys()) != {"id", "sha256"}:
            errors.append("receipt %d must have exactly keys id, sha256" % i)
            continue
        if not isinstance(r["id"], str) or not r["id"].strip() or any(c.isspace() for c in r["id"]):
            errors.append("receipt %d has a bad id" % i)
        if not isinstance(r["sha256"], str) or not SHA_RE.match(r["sha256"]):
            errors.append("receipt %d sha256 must be 64-hex lowercase" % i)
        ids.append(r["id"])
    if len(ids) != len(set(ids)):
        errors.append("receipt ids must be unique")
    if ids != sorted(ids):
        errors.append("receipts must be sorted by id")
    if not isinstance(data["receipts_sha256"], str) or not SHA_RE.match(data["receipts_sha256"]):
        errors.append("receipts_sha256 must be 64-hex lowercase")
    elif not errors and data["receipts_sha256"] != canonical_hash(receipts):
        errors.append("receipts_sha256 does not match canonical receipts hash")
    return errors


def build_rows(data):
    errors = validate_submission(data)
    if errors:
        raise ValueError("; ".join(errors))
    receipts = data["receipts"]
    return [{"id": r["id"], "sha256": r["sha256"], "submission": data["name"],
             "version": data["version"], "receipts_sha256": data["receipts_sha256"],
             "receipt_index": i, "receipt_count": len(receipts)} for i, r in enumerate(receipts)]


def main(argv=None):
    p = argparse.ArgumentParser(description="Convert a submission JSON into benchmark dataset rows (JSON Lines).")
    p.add_argument("--input", required=True, help="submission JSON file (name, version, receipts, receipts_sha256)")
    p.add_argument("--out", default=None, help="write dataset JSONL here (default: stdout)")
    args = p.parse_args(argv)
    try:
        with open(args.input, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as e:
        print("error: cannot read input: %s" % e, file=sys.stderr)
        return 2
    except ValueError as e:
        print("error: input is not valid JSON: %s" % e, file=sys.stderr)
        return 2
    try:
        rows = build_rows(data)
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        except OSError as e:
            print("error: cannot write output: %s" % e, file=sys.stderr)
            return 2
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
