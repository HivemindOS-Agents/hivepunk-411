#!/usr/bin/env python3
"""Offline OpenAPI operationId drift checker. Stdlib only, no network.

Extracts operationIds from an OpenAPI JSON document (paths ->
methods -> operationId) as "METHOD path" locations, or reads ids
line-by-line from a .txt list, or a JSON list of strings / objects
with operationId. Diffs two files: added, removed, moved (same id,
different location) and unchanged. Duplicate ids in one file are
drift. Exit 0 clean, 2 on drift, bad JSON or unreadable input.
"""
import argparse
import json
import sys

METHODS = ("get", "put", "post", "delete", "options", "head", "patch", "trace")


def extract_from_doc(doc):
    """Return {operationId: [locations]} from an OpenAPI-like dict."""
    out = {}
    paths = doc.get("paths") if isinstance(doc, dict) else None
    if not isinstance(paths, dict):
        return out
    for path, item in paths.items():
        if not isinstance(item, dict):
            continue
        if isinstance(item.get("operationId"), str) and item["operationId"].strip():
            out.setdefault(item["operationId"].strip(), []).append("* " + str(path))
        for method, op in item.items():
            if method.lower() not in METHODS or not isinstance(op, dict):
                continue
            oid = op.get("operationId")
            if isinstance(oid, str) and oid.strip():
                out.setdefault(oid.strip(), []).append(method.upper() + " " + str(path))
    return out


def extract_from_list(items):
    out = {}
    for i, it in enumerate(items):
        oid = None
        if isinstance(it, str):
            oid = it
        elif isinstance(it, dict) and isinstance(it.get("operationId"), str):
            oid = it["operationId"]
        if oid and oid.strip():
            out.setdefault(oid.strip(), []).append("list[%d]" % i)
    return out


def load(path):
    """Return ({id: [locations]}, errors)."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as e:
        return {}, ["cannot read %s: %s" % (path, e)]
    except UnicodeDecodeError as e:
        return {}, ["cannot read %s: not UTF-8 (%s)" % (path, e)]
    try:
        data = json.loads(text)
    except ValueError as e:
        if path.lower().endswith((".txt", ".tsv", ".csv")):
            items = [ln.strip() for ln in text.splitlines() if ln.strip()]
            return extract_from_list(items), []
        return {}, ["invalid JSON in %s: %s" % (path, e)]
    if isinstance(data, dict):
        m = extract_from_doc(data)
        if not m and not isinstance(data.get("paths"), dict):
            return {}, ["%s: no paths object (not an OpenAPI document or id list)" % path]
        return m, []
    if isinstance(data, list):
        return extract_from_list(data), []
    return {}, ["%s: top level must be an object or list" % path]


def diff(old, new):
    old_ids, new_ids = set(old), set(new)
    common = old_ids & new_ids
    moved = sorted(k for k in common if sorted(old[k]) != sorted(new[k]))
    _dups = sorted(
        [{"file": "old", "id": k, "locations": old[k]} for k in old if len(old[k]) > 1]
        + [{"file": "new", "id": k, "locations": new[k]} for k in new if len(new[k]) > 1],
        key=lambda d: (d["file"], d["id"]),
    )
    _seen = set()
    duplicates = []
    for _d in _dups:
        _key = (_d["id"], tuple(sorted(_d["locations"])))
        if _key not in _seen:
            _seen.add(_key)
            duplicates.append(_d)
    added = sorted(new_ids - old_ids)
    removed = sorted(old_ids - new_ids)
    clean = not (added or removed or moved or duplicates)
    return {
        "added": added,
        "removed": removed,
        "moved": [{"id": k, "old": sorted(old[k]), "new": sorted(new[k])} for k in moved],
        "unchanged": sorted(k for k in common if k not in moved),
        "duplicates": duplicates,
        "counts": {"added": len(added), "removed": len(removed), "moved": len(moved),
                   "unchanged": len(common) - len(moved), "duplicates": len(duplicates),
                   "old": len(old), "new": len(new)},
        "clean": clean,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline OpenAPI operationId drift checker. Exit 0 clean, 2 drift.")
    p.add_argument("old", metavar="OLD.json", help="baseline OpenAPI JSON or id list")
    p.add_argument("new", metavar="NEW.json", help="current OpenAPI JSON or id list")
    p.add_argument("--json", action="store_true", help="machine-readable report")
    a = p.parse_args(argv)
    old, errs_old = load(a.old)
    new, errs_new = load(a.new)
    errors = errs_old + errs_new
    report = diff(old, new)
    report["old_file"] = a.old
    report["new_file"] = a.new
    report["errors"] = errors
    report["ok"] = report["clean"] and not errors
    if a.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        c = report["counts"]
        print("old=%d new=%d added=%d removed=%d moved=%d unchanged=%d duplicates=%d" % (
            c["old"], c["new"], c["added"], c["removed"], c["moved"], c["unchanged"], c["duplicates"]))
        for label in ("added", "removed"):
            for k in report[label]:
                print("%s %s" % (label, k))
        for m in report["moved"]:
            print("moved %s %s -> %s" % (m["id"], m["old"], m["new"]))
        for d in report["duplicates"]:
            print("duplicate %s %s %s" % (d["file"], d["id"], d["locations"]))
        for e in errors:
            print("error: " + e)
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
