#!/usr/bin/env python3
"""Offline checker for an aither-fusion submission JSON. No network."""
import argparse
import json
import sys

FIELDS = [
    ("name", ("name", "title"), False),
    ("repo_url", ("repo_url", "repo", "url", "github"), True),
    ("description", ("description",), False),
    ("license", ("license",), False),
    ("task", ("task", "task_type"), False),
    ("dataset", ("dataset", "dataset_url"), False),
    ("metric", ("metric", "evaluation_metric"), False),
    ("contact", ("contact", "author", "owner"), False),
]


def is_url(v):
    if not isinstance(v, str) or any(c.isspace() for c in v):
        return False
    for p in ("https://", "http://"):
        if v.startswith(p):
            host = v[len(p):].split("/")[0].split("?")[0].split(":")[0]
            return "." in host and not host.startswith(".") and not host.endswith(".")
    return False


def check(data):
    errors = []
    if not isinstance(data, dict):
        return ["submission must be a JSON object"]
    for canon, syns, url in FIELDS:
        val = None
        for k in syns:
            v = data.get(k)
            if v not in (None, "", []):
                val = v
                break
        if val is None:
            errors.append("missing required field: %s" % canon)
        elif not isinstance(val, str) or not val.strip():
            errors.append("%s must be a non-empty string" % canon)
        elif url and not is_url(val.strip()):
            errors.append("%s must be an http(s) URL (got %r)" % (canon, val))
    if "tiers" in data and not (isinstance(data["tiers"], list) and data["tiers"]):
        errors.append("tiers must be a non-empty list")
    return errors


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh), []
    except OSError as e:
        return None, ["cannot read %s: %s" % (path, e)]
    except ValueError as e:
        return None, ["invalid JSON in %s: %s" % (path, e)]


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline checker for an aither-fusion submission JSON.")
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
