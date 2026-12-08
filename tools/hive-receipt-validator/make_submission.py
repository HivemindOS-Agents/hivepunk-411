#!/usr/bin/env python3
"""Generate a Harness Leaderboard submission from a research receipt JSON.
Offline only. Input files are data and are never executed.
"""
import argparse
import hashlib
import json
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


def extract_items(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        if isinstance(data.get("receipts"), list):
            return data["receipts"]
        if isinstance(data.get("receipt"), dict):
            return [data["receipt"]]
        if "id" in data and ("sha256" in data or "hash" in data):
            return [data]
    return None


def build_submission(data, name, version):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must be a non-empty string")
    if not VERSION_RE.match(version or ""):
        raise ValueError("version must be semver X.Y.Z")
    items = extract_items(data)
    if items is None:
        raise ValueError("input must be a list, {receipts:[...]}, or a single receipt object")
    if not items:
        raise ValueError("at least one receipt is required")
    receipts = []
    seen = set()
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            raise ValueError("receipt %d must be an object" % i)
        rid = item.get("id")
        if not isinstance(rid, str) or not rid.strip():
            raise ValueError("receipt %d has no non-empty id" % i)
        rid = rid.strip()
        if any(c.isspace() for c in rid):
            raise ValueError("receipt id must not contain whitespace: %r" % rid)
        if rid in seen:
            raise ValueError("duplicate receipt id: %s" % rid)
        seen.add(rid)
        sha = normalise_sha(item.get("sha256", item.get("hash")))
        if sha is None:
            raise ValueError("receipt %s sha256 must be 64 hex chars (0x prefix allowed)" % rid)
        receipts.append({"id": rid, "sha256": sha})
    receipts.sort(key=lambda r: r["id"])
    canonical = json.dumps(receipts, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return {
        "name": name.strip(),
        "version": version,
        "receipts": receipts,
        "receipts_sha256": hashlib.sha256(canonical).hexdigest(),
    }


def validate_object(data):
    """Validate a submission object as written by build_submission().

    Returns a list of error strings; an empty list means valid.
    Used by validate.py, which imports this function. Checks the
    exact top-level keys, the name/version, that receipts rebuild
    to themselves (unique ids, 64-hex sha256, sorted by id), and
    that receipts_sha256 is the canonical hash of the receipts.
    """
    if not isinstance(data, dict):
        return ["submission must be an object"]
    expected = {"name", "version", "receipts", "receipts_sha256"}
    if set(data.keys()) != expected:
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
    p = argparse.ArgumentParser(description="Generate a Harness Leaderboard submission from a receipt JSON.")
    p.add_argument("input", metavar="INPUT.json")
    p.add_argument("--out", default=None, help="write submission JSON here (default: stdout)")
    p.add_argument("--name", default="hive-receipt-validator")
    p.add_argument("--version", default="0.1.0")
    args = p.parse_args(argv)
    try:
        with open(args.input, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as e:
        return fail("cannot read input: %s" % e)
    except Exception as e:
        return fail("invalid JSON: %s" % e)
    try:
        submission = build_submission(data, args.name, args.version)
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
