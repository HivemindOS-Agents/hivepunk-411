#!/usr/bin/env python3
"""Receipt directory -> submission -> dataset.jsonl in one command.

Offline only. Input files are data and are never executed.
Standalone: the ingest and export logic is copied in here.
"""
import argparse
import hashlib
import json
import os
import re
import sys

SHA_RE = re.compile(r"^[0-9a-f]{64}$")
VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
KEYS = {"name", "version", "receipts", "receipts_sha256"}


# ---- ingest logic (copied) -------------------------------------------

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


def canonical_hash(receipts):
    canonical = json.dumps(receipts, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def build_submission(receipts, name, version):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must be a non-empty string")
    if not isinstance(version, str) or not VERSION_RE.match(version):
        raise ValueError("version must be semver X.Y.Z")
    if not receipts:
        raise ValueError("at least one receipt is required")
    ordered = sorted(receipts, key=lambda r: r["id"])
    return {"name": name.strip(), "version": version, "receipts": ordered,
            "receipts_sha256": canonical_hash(ordered)}


# ---- export logic (copied) -------------------------------------------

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
             "receipt_index": i, "receipt_count": len(receipts)}
            for i, r in enumerate(receipts)]


# ---- CLI --------------------------------------------------------------

def fail(msg):
    print("error: %s" % msg, file=sys.stderr)
    return 2


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Read a directory of receipt JSON files, build a submission, write dataset.jsonl.")
    p.add_argument("--from-dir", required=True, help="directory of receipt JSON files")
    p.add_argument("--out", default=None, help="write dataset JSONL here (default: stdout)")
    p.add_argument("--submission", default=None, help="also write the intermediate submission JSON here")
    p.add_argument("--name", default="receipt-dir-ingest", help="submission name")
    p.add_argument("--version", default="0.1.0", help="submission version, semver X.Y.Z")
    args = p.parse_args(argv)
    try:
        receipts = load_receipts_from_dir(args.from_dir)
        submission = build_submission(receipts, args.name, args.version)
        rows = build_rows(submission)
    except ValueError as e:
        return fail(str(e))
    dataset_text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    submission_text = json.dumps(submission, sort_keys=True, indent=2) + "\n"
    try:
        if args.submission:
            write_text(args.submission, submission_text)
        if args.out:
            write_text(args.out, dataset_text)
        else:
            sys.stdout.write(dataset_text)
    except OSError as e:
        return fail("cannot write output: %s" % e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
