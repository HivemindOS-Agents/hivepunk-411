#!/usr/bin/env python3
"""Offline validator for a hive research receipt JSON file. Stdlib only.

A receipt is a JSON object with:
  title      non-empty string
  source_url http(s) URL string
  retrieved  ISO date string (YYYY-MM-DD, optionally followed by T...)
  claim      non-empty string
  status     one of: confirmed, partial, unknown
  evidence   non-empty list of non-empty strings

Exit 0 on GO, 2 on NO-GO, bad JSON, unreadable file, or non-object.
Never fetches URLs, never executes anything; contents are data only.
"""
import argparse
import datetime
import json
import sys

STATUSES = ("confirmed", "partial", "unknown")
REQUIRED = ("title", "source_url", "retrieved", "claim", "status", "evidence")


def is_url(v):
    if not isinstance(v, str) or any(c.isspace() for c in v):
        return False
    for p in ("https://", "http://"):
        if v.startswith(p):
            host = v[len(p):].split("/")[0].split("?")[0].split("#")[0].split(":")[0]
            return "." in host and not host.startswith(".") and not host.endswith(".")
    return False


def is_date(v):
    if not isinstance(v, str) or len(v) < 10:
        return False
    try:
        datetime.date.fromisoformat(v[:10])
    except ValueError:
        return False
    if len(v) == 10:
        return True
    return v[10] in ("T", " ")


def check(data):
    errors = []
    if not isinstance(data, dict):
        return ["receipt must be a JSON object"]
    for f in REQUIRED:
        if f not in data or data[f] in (None, "", []):
            errors.append("missing required field: %s" % f)
    if "title" in data and (not isinstance(data["title"], str) or not data["title"].strip()):
        errors.append("title must be a non-empty string")
    if "claim" in data and (not isinstance(data["claim"], str) or not data["claim"].strip()):
        errors.append("claim must be a non-empty string")
    if "source_url" in data and data["source_url"] not in (None, ""):
        if not is_url(data["source_url"]):
            errors.append("source_url must be an http(s) URL (got %r)" % data["source_url"])
    if "retrieved" in data and data["retrieved"] not in (None, ""):
        if not is_date(data["retrieved"]):
            errors.append("retrieved must be an ISO date YYYY-MM-DD (got %r)" % data["retrieved"])
    if "status" in data and data["status"] not in (None, ""):
        if data["status"] not in STATUSES:
            errors.append("status must be one of %s (got %r)" % (", ".join(STATUSES), data["status"]))
    if "evidence" in data and data["evidence"] not in (None, "", []):
        ev = data["evidence"]
        if not isinstance(ev, list) or not ev or any(not isinstance(x, str) or not x.strip() for x in ev):
            errors.append("evidence must be a non-empty list of non-empty strings")
    return errors


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh), []
    except OSError as e:
        return None, ["cannot read %s: %s" % (path, e)]
    except UnicodeDecodeError as e:
        return None, ["cannot read %s: not UTF-8 (%s)" % (path, e)]
    except ValueError as e:
        return None, ["invalid JSON in %s: %s" % (path, e)]


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline validator for a hive research receipt JSON.")
    p.add_argument("file", nargs="?", metavar="FILE")
    p.add_argument("--input", metavar="PATH")
    p.add_argument("--json", action="store_true", help="machine-readable report")
    a = p.parse_args(argv)
    path = a.input or a.file
    if not path:
        p.error("a FILE or --input PATH is required")
    data, errs = load(path)
    if not errs:
        errs = check(data)
    go = not errs
    if a.json:
        print(json.dumps({"file": path, "verdict": "GO" if go else "NO-GO", "errors": errs}, indent=2, sort_keys=True))
    else:
        print(("GO " if go else "NO-GO ") + path)
        for e in errs:
            print("- " + e)
    return 0 if go else 2


if __name__ == "__main__":
    sys.exit(main())
