#!/usr/bin/env python3
"""Offline checker for JSONL dataset rows. Stdlib only, no network.

Reports invalid JSON lines, non-object rows, missing required fields,
empty-string values, type drift across rows, and exact duplicate rows.
Exit 0 clean, 2 on issues or unreadable input.
"""
import argparse
import json
import sys


def _type_name(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, (int, float)):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "list"
    return "object"


def check_lines(lines, required=()):
    issues = []
    seen = {}
    types = {}
    rows = 0
    for i, raw in enumerate(lines, 1):
        text = raw.strip()
        if not text:
            continue
        try:
            row = json.loads(text)
        except ValueError as e:
            issues.append({"line": i, "kind": "invalid_json", "detail": str(e)})
            continue
        if not isinstance(row, dict):
            issues.append({"line": i, "kind": "not_object", "detail": _type_name(row)})
            continue
        rows += 1
        for f in required:
            if f not in row:
                issues.append({"line": i, "kind": "missing_field", "detail": f})
        for k, v in row.items():
            if isinstance(v, str) and not v.strip():
                issues.append({"line": i, "kind": "empty_value", "detail": k})
            if v is None:
                continue
            t = _type_name(v)
            first = types.setdefault(k, (t, i))
            if first[0] != t:
                issues.append({"line": i, "kind": "type_drift",
                               "detail": "%s: %s (line %d) vs %s" % (k, first[0], first[1], t)})
        key = json.dumps(row, sort_keys=True)
        if key in seen:
            issues.append({"line": i, "kind": "duplicate", "detail": "same as line %d" % seen[key]})
        else:
            seen[key] = i
    return {"rows": rows, "issues": issues, "verdict": "CLEAN" if not issues else "ISSUES"}


def check_file(path, required=()):
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except (OSError, UnicodeDecodeError) as e:
        return {"rows": 0, "issues": [{"line": 0, "kind": "unreadable", "detail": str(e)}],
                "verdict": "ISSUES"}
    return check_lines(lines, required)


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline checker for JSONL dataset rows.")
    p.add_argument("file", help="path to a .jsonl file")
    p.add_argument("--require", action="append", default=[], help="required field; repeatable")
    p.add_argument("--json", action="store_true", help="machine-readable report")
    a = p.parse_args(argv)
    rep = check_file(a.file, a.require)
    if a.json:
        print(json.dumps(rep, indent=2, sort_keys=True))
    else:
        print("%s rows=%d issues=%d" % (rep["verdict"], rep["rows"], len(rep["issues"])))
        for x in rep["issues"]:
            print("- line %d %s: %s" % (x["line"], x["kind"], x["detail"]))
    return 0 if rep["verdict"] == "CLEAN" else 2


if __name__ == "__main__":
    sys.exit(main())
