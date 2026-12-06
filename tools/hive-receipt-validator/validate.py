#!/usr/bin/env python3
"""Offline validator for hive receipt submissions (stdlib only).

Accepts either:
  * a receipts list: [{id, sha256}, ...]  (e.g. sample_receipts.json), or
  * a submission object with exactly name, version, receipts,
    receipts_sha256 (as written by make_submission.py), including
    the receipts_sha256 hash check.

Usage: python3 validate.py PATH_TO_JSON
Exit 0 = all valid, 1 = any invalid, 2 = unreadable/bad JSON/usage.
Input files are data, never executed. No network.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    import make_submission as _ms
    validate_object = _ms.validate_object
except Exception:
    validate_object = None

SHA_RE = re.compile(r"^[0-9a-f]{64}$")


def load_schema():
    path = os.path.join(HERE, "receipt_schema.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def validate_receipt(r, i=0):
    errors = []
    prefix = "receipt %d: " % i
    if not isinstance(r, dict):
        return [prefix + "must be an object"]
    if set(r.keys()) != {"id", "sha256"}:
        return [prefix + "must have exactly keys id, sha256"]
    if not isinstance(r["id"], str) or not r["id"].strip():
        errors.append(prefix + "id must be a non-empty string")
    if not isinstance(r["sha256"], str) or not SHA_RE.match(r["sha256"]):
        errors.append(prefix + "sha256 must be 64 lowercase hex chars")
    return errors


def validate_receipts_list(data):
    if not isinstance(data, list) or not data:
        return ["receipts must be a non-empty list"]
    errors = []
    seen = set()
    for i, r in enumerate(data):
        errors.extend(validate_receipt(r, i))
        if isinstance(r, dict) and isinstance(r.get("id"), str):
            if r["id"] in seen:
                errors.append("duplicate receipt id %r" % r["id"])
            seen.add(r["id"])
    return errors


def validate_data(data):
    if isinstance(data, list):
        return validate_receipts_list(data)
    if isinstance(data, dict):
        if validate_object is not None:
            return validate_object(data)
        return ["make_submission.py unavailable for submission validation"]
    return ["top level must be a list or a submission object"]


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("error: usage: python3 validate.py PATH_TO_JSON", file=sys.stderr)
        return 2
    path = args[0]
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as exc:
        print("error: cannot read %r: %s" % (path, exc), file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print("error: invalid JSON in %r: %s" % (path, exc), file=sys.stderr)
        return 2
    errors = validate_data(data)
    if errors:
        for e in errors:
            print("invalid: " + e)
        return 1
    count = len(data) if isinstance(data, list) else 1
    print("valid: %d receipt(s) passed" % count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
