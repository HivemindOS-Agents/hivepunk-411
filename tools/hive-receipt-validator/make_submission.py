#!/usr/bin/env python3
"""Generate and validate a hive receipt submission (offline, stdlib only).

Usage:
  python3 make_submission.py --name NAME --version X.Y.Z --out-dir DIR
  python3 make_submission.py --validate PATH_TO_SUBMISSION_JSON

Generation writes DIR/submission.json deterministically (sorted keys,
no timestamp) and then validates it. Validation checks: top-level is
an object with exactly name/version/receipts; name is a non-empty
string; version is X.Y.Z with non-negative integers; receipts is a
list of objects each with exactly id (non-empty string) and sha256
(64 lowercase hex chars); receipt ids are unique; the embedded
receipts_sha256 equals the SHA-256 of the canonical receipts JSON.
Input files are data, never executed. Exit 0 ok, 2 on error.
"""
import argparse
import hashlib
import json
import os
import re
import sys

VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
TOP_KEYS = {"name", "version", "receipts", "receipts_sha256"}
RECEIPT_KEYS = {"id", "sha256"}


def receipts_hash(receipts):
    canonical = json.dumps(receipts, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_submission(name, version, receipts=None):
    if receipts is None:
        receipts = [{"id": "receipt-1", "sha256": hashlib.sha256(b"hive-receipt-validator sample receipt").hexdigest()}]
    obj = {"name": name, "version": version, "receipts": receipts, "receipts_sha256": receipts_hash(receipts)}
    errors = validate_object(obj)
    if errors:
        raise ValueError("; ".join(errors))
    return obj


def validate_object(obj):
    errors = []
    if not isinstance(obj, dict):
        return ["submission must be a JSON object"]
    if set(obj.keys()) != TOP_KEYS:
        errors.append("top-level keys must be exactly %s; got %s" % (sorted(TOP_KEYS), sorted(obj.keys())))
        return errors
    if not isinstance(obj["name"], str) or not obj["name"].strip():
        errors.append("name must be a non-empty string")
    if not isinstance(obj["version"], str) or not VERSION_RE.match(obj["version"]):
        errors.append("version must be X.Y.Z (e.g. 0.1.0)")
    if not isinstance(obj["receipts"], list) or not obj["receipts"]:
        errors.append("receipts must be a non-empty list")
        return errors
    seen = set()
    for i, r in enumerate(obj["receipts"]):
        if not isinstance(r, dict) or set(r.keys()) != RECEIPT_KEYS:
            errors.append("receipt %d must have exactly keys %s" % (i, sorted(RECEIPT_KEYS)))
            continue
        if not isinstance(r["id"], str) or not r["id"].strip():
            errors.append("receipt %d id must be a non-empty string" % i)
        elif r["id"] in seen:
            errors.append("duplicate receipt id %r" % r["id"])
        else:
            seen.add(r["id"])
        if not isinstance(r["sha256"], str) or not SHA_RE.match(r["sha256"]):
            errors.append("receipt %d sha256 must be 64 lowercase hex chars" % i)
    if not errors and obj.get("receipts_sha256") != receipts_hash(obj["receipts"]):
        errors.append("receipts_sha256 does not match receipts")
    return errors


def validate_file(path):
    try:
        with open(path, encoding="utf-8") as fh:
            obj = json.load(fh)
    except OSError as exc:
        raise ValueError("cannot read %r: %s" % (path, exc))
    except json.JSONDecodeError as exc:
        raise ValueError("invalid JSON in %r: %s" % (path, exc))
    errors = validate_object(obj)
    if errors:
        raise ValueError("; ".join(errors))
    return obj


def write_submission(obj, out_dir):
    if not os.path.isdir(out_dir):
        raise ValueError("out-dir does not exist or is not a directory: %s" % out_dir)
    path = os.path.join(out_dir, "submission.json")
    text = json.dumps(obj, sort_keys=True, indent=2) + "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return path


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--name", default="hive-receipt-validator")
    p.add_argument("--version", default="0.1.0")
    p.add_argument("--out-dir", default=None)
    p.add_argument("--validate", default=None, metavar="PATH")
    args = p.parse_args(argv)
    try:
        if args.validate:
            validate_file(args.validate)
            print("ok: %s is valid" % args.validate)
            return 0
        if not args.out_dir:
            raise ValueError("--out-dir is required (or use --validate PATH)")
        obj = build_submission(args.name, args.version)
        path = write_submission(obj, args.out_dir)
        validate_file(path)
        print("name=%s version=%s wrote %s" % (obj["name"], obj["version"], path))
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
