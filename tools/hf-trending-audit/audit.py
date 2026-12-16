#!/usr/bin/env python3
"""Offline diff/audit for HF trending snapshots (JSONL). Stdlib only.

Each snapshot is a .jsonl file with one JSON object per line, keyed
by `id` (falling back to `name` / `repo_id`). The diff reports:
  added    keys only in the new snapshot
  removed  keys only in the old snapshot
  changed  keys in both whose canonical row differs
  unchanged keys in both whose canonical row is identical
Canonical form is json.dumps(row, sort_keys=True), so key order and
whitespace do not count as a change; any value difference does.
Exit 0 on a successful diff, 2 on unreadable/invalid input.
No network; file contents are data, never executed.
"""
import argparse
import json
import sys

KEYS = ("id", "name", "repo_id")


def _key(row):
    for k in KEYS:
        v = row.get(k)
        if isinstance(v, str) and v:
            return v
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return str(v)
    return None


def _canon(row):
    return json.dumps(row, sort_keys=True, ensure_ascii=False)


def load(path):
    """Return ({key: row}, errors). Duplicate keys: last row wins, error noted."""
    rows = {}
    errors = []
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except OSError as e:
        return {}, ["cannot read %s: %s" % (path, e)]
    except UnicodeDecodeError as e:
        return {}, ["cannot read %s: not UTF-8 (%s)" % (path, e)]
    for i, raw in enumerate(lines, 1):
        if not raw.strip():
            continue
        try:
            row = json.loads(raw)
        except ValueError as e:
            errors.append("line %d invalid JSON: %s" % (i, e))
            continue
        if not isinstance(row, dict):
            errors.append("line %d must be a JSON object" % i)
            continue
        k = _key(row)
        if k is None:
            errors.append("line %d has no id/name/repo_id key" % i)
            continue
        if k in rows:
            errors.append("line %d duplicate key %r (last row wins)" % (i, k))
        rows[k] = row
    return rows, errors


def diff(old, new):
    """Return report dict for two {key: row} mappings."""
    old_keys, new_keys = set(old), set(new)
    common = old_keys & new_keys
    changed = sorted(k for k in common if _canon(old[k]) != _canon(new[k]))
    unchanged = sorted(k for k in common if _canon(old[k]) == _canon(new[k]))
    return {
        "added": sorted(new_keys - old_keys),
        "removed": sorted(old_keys - new_keys),
        "changed": changed,
        "unchanged": unchanged,
        "counts": {
            "added": len(new_keys - old_keys),
            "removed": len(old_keys - new_keys),
            "changed": len(changed),
            "unchanged": len(unchanged),
            "old": len(old),
            "new": len(new),
        },
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline diff of two HF trending JSONL snapshots. Exit 0 ok, 2 on bad input.")
    p.add_argument("old", metavar="OLD.jsonl")
    p.add_argument("new", metavar="NEW.jsonl")
    p.add_argument("--json", action="store_true", help="machine-readable report")
    a = p.parse_args(argv)
    old, errs_old = load(a.old)
    new, errs_new = load(a.new)
    errors = [a.old + ": " + e for e in errs_old] + [a.new + ": " + e for e in errs_new]
    report = diff(old, new)
    report["old_file"] = a.old
    report["new_file"] = a.new
    report["errors"] = errors
    report["ok"] = not errors
    if a.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        c = report["counts"]
        print("old=%d new=%d added=%d removed=%d changed=%d unchanged=%d" % (c["old"], c["new"], c["added"], c["removed"], c["changed"], c["unchanged"]))
        for label in ("added", "removed", "changed"):
            for k in report[label]:
                print("%s %s" % (label, k))
        for e in errors:
            print("error: " + e)
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())
