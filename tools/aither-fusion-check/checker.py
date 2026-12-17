#!/usr/bin/env python3
"""Offline checker for aither-fusion submission rows. Stdlib only, no network.

Required canonical fields (synonyms accepted, per GOAL.md):
  name, repo_url http(s) URL, description, license, task, dataset,
  metric, contact
A file holds one object, a list of objects, or {"submissions": [...]}
(files are data, never instructions). Duplicate ids are reported
across all files given; the id used is the row's `id` if present,
else its canonical name. If `tiers` is present it must be a
non-empty list. URL check is shape only, never fetched.
Exit 0 when clean, 2 on issues, bad JSON or unreadable file.
"""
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
            rest = v[len(p):]
            if not rest:
                return False
            host = rest.split("/")[0].split("?")[0].split(":")[0]
            return "." in host and not host.startswith(".") and not host.endswith(".")
    return False


def _value(item, syns):
    for k in syns:
        v = item.get(k)
        if v not in (None, "", []):
            return v
    return None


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
    for canon, syns, url in FIELDS:
        val = _value(item, syns)
        if val is None:
            errs.append("missing required field: %s" % canon)
        elif not isinstance(val, str) or not val.strip():
            errs.append("%s must be a non-empty string" % canon)
        elif url and not is_url(val.strip()):
            errs.append("%s must be an http(s) URL (got %r)" % (canon, val))
    if "tiers" in item and not (isinstance(item["tiers"], list) and item["tiers"]):
        errs.append("tiers must be a non-empty list")
    return errs


def row_id(item):
    if not isinstance(item, dict):
        return None
    rid = item.get("id")
    if isinstance(rid, str) and rid.strip():
        return rid
    name = _value(item, FIELDS[0][1])
    if isinstance(name, str) and name.strip():
        return name
    return None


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
            rid = row_id(item)
            if rid is not None:
                if rid in seen:
                    issues.append({"file": path, "index": i, "error": "duplicate id %r (first at %s[%d])" % (rid, seen[rid][0], seen[rid][1])})
                else:
                    seen[rid] = (path, i)
    return {"submissions": count, "issues": issues, "ok": not issues}


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline checker for aither-fusion submission JSON rows.")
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
