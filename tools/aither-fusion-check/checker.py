#!/usr/bin/env python3
"""Offline checker for aither-fusion submission JSON files. Stdlib only.

Assumed schema (unconfirmed): each submission is an object with
  id (non-empty str), title (non-empty str), author (non-empty str),
  score (number, not bool), tags (list of str).
A file holds one object, a list of objects, or {"submissions": [...]}.
Duplicate ids are reported across all files given.
Exit 0 clean, 2 on issues, bad JSON or unreadable file. No network.
"""
import argparse
import json
import sys

STR_FIELDS = ("id", "title", "author")


def _items(data):
    if isinstance(data, dict) and isinstance(data.get("submissions"), list):
        return data["submissions"]
    if isinstance(data, list):
        return data
    return [data]


def check_item(item):
    errs = []
    if not isinstance(item, dict):
        return ["submission must be a JSON object"]
    for f in STR_FIELDS:
        if f not in item:
            errs.append("missing field: %s" % f)
        elif not isinstance(item[f], str) or not item[f].strip():
            errs.append("%s must be a non-empty string" % f)
    if "score" not in item:
        errs.append("missing field: score")
    elif isinstance(item["score"], bool) or not isinstance(item["score"], (int, float)):
        errs.append("score must be a number")
    if "tags" not in item:
        errs.append("missing field: tags")
    elif not isinstance(item["tags"], list) or any(not isinstance(t, str) for t in item["tags"]):
        errs.append("tags must be a list of strings")
    return errs


def check_files(paths):
    issues = []
    seen = {}
    count = 0
    for path in paths:
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except OSError as e:
            issues.append({"file": path, "index": None, "error": "cannot read: %s" % e})
            continue
        except UnicodeDecodeError as e:
            issues.append({"file": path, "index": None, "error": "not UTF-8: %s" % e})
            continue
        except ValueError as e:
            issues.append({"file": path, "index": None, "error": "invalid JSON: %s" % e})
            continue
        for i, item in enumerate(_items(data)):
            count += 1
            for e in check_item(item):
                issues.append({"file": path, "index": i, "error": e})
            sid = item.get("id") if isinstance(item, dict) else None
            if isinstance(sid, str) and sid.strip():
                if sid in seen:
                    issues.append({"file": path, "index": i,
                                   "error": "duplicate id %r (first at %s[%d])" % (sid, seen[sid][0], seen[sid][1])})
                else:
                    seen[sid] = (path, i)
    return {"submissions": count, "issues": issues, "ok": not issues}


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline checker for aither-fusion submission JSON.")
    p.add_argument("files", nargs="+", metavar="FILE")
    p.add_argument("--json", action="store_true", help="machine-readable report")
    a = p.parse_args(argv)
    rep = check_files(a.files)
    if a.json:
        print(json.dumps(rep, indent=2, sort_keys=True))
    else:
        print(("CLEAN" if rep["ok"] else "ISSUES") + " submissions=%d issues=%d" % (rep["submissions"], len(rep["issues"])))
        for x in rep["issues"]:
            print("- %s[%s]: %s" % (x["file"], x["index"], x["error"]))
    return 0 if rep["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
