#!/usr/bin/env python3
"""Ingest a directory of receipt JSON files into one submission.
Offline only. Input files are data and are never executed.
"""
import argparse
import hashlib
import json
import os
import re
import sys

SHA_RE = re.compile(r"^[0-9a-f]{64}$")
VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")


def fail(msg):
    print("error: %s" % msg, file=sys.stderr)
    return 2


def normalise_sha(value):
    if not isinstance(value, str):
        return None
    s = value.strip().lower()
    if s.startswith("0x"):
        s = s[2:]
    return s if SHA_RE.match(s) else None


def normalise_receipt(item):
    if not isinstance(item, dict):
        return None
    rid = item.get("id")
    if not isinstance(rid, str) or not rid.strip() or any(c.isspace() for c in rid.strip()):
        return None
    sha = None
    for key in ("sha256", "hash"):
        sha = normalise_sha(item.get(key))
        if sha is not None:
            break
    if sha is None:
        return None
    return {"id": rid.strip(), "sha256": sha}


def items_from_data(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        if isinstance(data.get("receipts"), list):
            return data["receipts"]
        return [data]
    return []


def load_receipts_from_dir(directory):
    if not os.path.isdir(directory):
        raise ValueError("from-dir is not a directory: %s" % directory)
    receipts = []
    seen = set()
    for name in sorted(os.listdir(directory)):
        if not name.lower().endswith(".json"):
            continue
        path = os.path.join(directory, name)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        for item in items_from_data(data):
            r = normalise_receipt(item)
            if r is None:
                continue
            if r["id"] in seen:
                raise ValueError("duplicate receipt id: %s" % r["id"])
            seen.add(r["id"])
            receipts.append(r)
    receipts.sort(key=lambda r: r["id"])
    if not receipts:
        raise ValueError("no usable receipts found in %s" % directory)
    return receipts


def build_submission(receipts, name, version):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must be a non-empty string")
    if not VERSION_RE.match(version or ""):
        raise ValueError("version must be semver X.Y.Z")
    if not receipts:
        raise ValueError("at least one receipt is required")
    ordered = sorted(receipts, key=lambda r: r["id"])
    canonical = json.dumps(ordered, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return {"name": name.strip(), "version": version, "receipts": ordered,
            "receipts_sha256": hashlib.sha256(canonical).hexdigest()}


def validate_object(data):
    if not isinstance(data, dict):
        return ["submission must be an object"]
    if set(data.keys()) != {"name", "version", "receipts", "receipts_sha256"}:
        return ["submission must have exactly keys name, version, receipts, receipts_sha256"]
    try:
        rebuilt = build_submission(data.get("receipts"), data.get("name"), data.get("version"))
    except ValueError as exc:
        return [str(exc)]
    errors = []
    if data["receipts"] != rebuilt["receipts"]:
        errors.append("receipts must be sorted by id with 64-hex lowercase sha256 values")
    if data.get("receipts_sha256") != rebuilt["receipts_sha256"]:
        errors.append("receipts_sha256 does not match canonical receipts hash")
    return errors


def main(argv=None):
    p = argparse.ArgumentParser(description="Build a submission from every receipt JSON in a directory.")
    p.add_argument("--from-dir", required=True, help="directory of receipt JSON files")
    p.add_argument("--out", default=None, help="write submission JSON here (default: stdout)")
    p.add_argument("--name", default="receipt-dir-ingest")
    p.add_argument("--version", default="0.1.0")
    args = p.parse_args(argv)
    try:
        receipts = load_receipts_from_dir(args.from_dir)
        submission = build_submission(receipts, args.name, args.version)
    except ValueError as e:
        return fail(str(e))
    text = json.dumps(submission, sort_keys=True, indent=2) + "\n"
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        except OSError as e:
            return fail("cannot write output: %s" % e)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
