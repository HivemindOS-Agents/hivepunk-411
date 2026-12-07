#!/usr/bin/env python3
"""Offline inventory of a local Hugging Face dataset-search JSON export.

Reads JSON only from a local file (no network, no live API call).
Accepts a top-level list of rows, or an object with a list under
'datasets', 'items' or 'results'. Each row is normalised to:
  dataset_id, task, pipeline_tag, downloads, likes,
  last_modified, author, missing_fields
Missing or blank string fields are labelled UNKNOWN; missing
numeric fields are UNKNOWN too. Invalid rows are still written
(with UNKNOWN where unusable) and make the exit code 1.

Flags:
  --dedupe-by-id  keep only the first row per dataset_id
                  (duplicates_removed reports how many were dropped)
  --summary       also write <prefix>.summary.txt with counts and
                  per-column UNKNOWN tallies, and include those
                  tallies in the JSON output under "summary"

Usage:
  python3 inventory.py INPUT.json --out-dir DIR
  python3 inventory.py INPUT.json --out-dir DIR --prefix inventory
  python3 inventory.py INPUT.json --out-dir DIR --dedupe-by-id --summary
Exit 0 = all rows valid, 1 = some rows invalid, 2 = unreadable/usage.
Input files are data, never executed. No network.
"""
import argparse
import csv
import json
import os
import sys

UNKNOWN = "UNKNOWN"
COLUMNS = ["dataset_id", "task", "pipeline_tag", "downloads", "likes", "last_modified", "author", "missing_fields"]
# source key aliases per output column, in preference order
ALIASES = {
    "dataset_id": ("dataset_id", "id", "name", "repo_id"),
    "task": ("task", "task_categories", "tasks"),
    "pipeline_tag": ("pipeline_tag", "pipeline"),
    "downloads": ("downloads", "download_count"),
    "likes": ("likes", "like_count"),
    "last_modified": ("last_modified", "lastModified", "updated_at"),
    "author": ("author", "owner"),
}
LIST_KEYS = ("datasets", "items", "results")


def _first(row, keys):
    for k in keys:
        if k in row and row[k] is not None and row[k] != "":
            return row[k], True
    return None, False


def _stringify(value):
    if isinstance(value, list):
        parts = [str(v).strip() for v in value if str(v).strip()]
        return ";".join(parts) if parts else UNKNOWN
    if isinstance(value, (dict, bool)):
        return UNKNOWN
    text = str(value).strip()
    return text if text else UNKNOWN


def validate_row(row):
    """Return list of error strings for a raw row (empty = valid)."""
    errors = []
    if not isinstance(row, dict):
        return ["row must be a JSON object"]
    ds, ok = _first(row, ALIASES["dataset_id"])
    if not ok or not isinstance(ds, str) or not ds.strip():
        errors.append("dataset_id/id must be a non-empty string")
    elif any(c.isspace() for c in ds.strip()):
        errors.append("dataset_id must not contain whitespace")
    for col in ("downloads", "likes"):
        val, present = _first(row, ALIASES[col])
        if present:
            if isinstance(val, bool) or not isinstance(val, (int, float)) or val != val:
                errors.append("%s must be a number" % col)
            elif val < 0:
                errors.append("%s must be >= 0" % col)
            elif isinstance(val, float) and not val.is_integer():
                errors.append("%s must be an integer count" % col)
    for col in ("task", "pipeline_tag", "last_modified", "author"):
        val, present = _first(row, ALIASES[col])
        if present and isinstance(val, (dict, bool)):
            errors.append("%s must be a string or list" % col)
    return errors


def normalise_row(row):
    errors = validate_row(row)
    if not isinstance(row, dict):
        out = {c: UNKNOWN for c in COLUMNS}
        out["missing_fields"] = ";".join(COLUMNS[:-1])
        out["_errors"] = errors
        return out
    out = {}
    missing = []
    for col in ("dataset_id", "task", "pipeline_tag", "last_modified", "author"):
        val, present = _first(row, ALIASES[col])
        if not present:
            out[col] = UNKNOWN
            missing.append(col)
        else:
            out[col] = _stringify(val)
            if out[col] == UNKNOWN:
                missing.append(col)
    for col in ("downloads", "likes"):
        val, present = _first(row, ALIASES[col])
        if present and isinstance(val, (int, float)) and not isinstance(val, bool) and val >= 0 and float(val).is_integer():
            out[col] = int(val)
        else:
            out[col] = UNKNOWN
            missing.append(col)
    ordered = {c: out[c] for c in COLUMNS[:-1]}
    ordered["missing_fields"] = ";".join(missing) if missing else ""
    ordered["_errors"] = errors
    return ordered


def dedupe_by_id(rows):
    """Keep first row per dataset_id; return (kept, removed_count)."""
    seen = set()
    kept = []
    removed = 0
    for r in rows:
        key = r.get("dataset_id", UNKNOWN)
        if key in seen:
            removed += 1
            continue
        seen.add(key)
        kept.append(r)
    return kept, removed


def build_summary(rows, duplicates_removed):
    invalid = [r for r in rows if r.get("_errors")]
    unknown = {c: sum(1 for r in rows if r.get(c) == UNKNOWN) for c in COLUMNS[:-1]}
    return {
        "count": len(rows),
        "valid": len(rows) - len(invalid),
        "invalid": len(invalid),
        "duplicates_removed": duplicates_removed,
        "unknown": unknown,
    }


def summary_text(summary):
    lines = [
        "count: %d" % summary["count"],
        "valid: %d" % summary["valid"],
        "invalid: %d" % summary["invalid"],
        "duplicates_removed: %d" % summary["duplicates_removed"],
    ]
    for col in COLUMNS[:-1]:
        lines.append("unknown_%s: %d" % (col, summary["unknown"][col]))
    return "\n".join(lines) + "\n"


def load_rows(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as exc:
        raise ValueError("cannot read %r: %s" % (path, exc))
    except json.JSONDecodeError as exc:
        raise ValueError("invalid JSON in %r: %s" % (path, exc))
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in LIST_KEYS:
            if isinstance(data.get(key), list):
                return data[key]
        return [data]
    raise ValueError("top level must be a list or an object containing a list")


def write_outputs(rows, out_dir, prefix, duplicates_removed=0, want_summary=False):
    if not os.path.isdir(out_dir):
        raise ValueError("out-dir does not exist or is not a directory: %s" % out_dir)
    summary = build_summary(rows, duplicates_removed)
    csv_path = os.path.join(out_dir, prefix + ".csv")
    json_path = os.path.join(out_dir, prefix + ".json")
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({c: r[c] for c in COLUMNS})
    clean = [{c: r[c] for c in COLUMNS} for r in rows]
    payload = {"count": summary["count"], "valid": summary["valid"], "invalid": summary["invalid"], "duplicates_removed": duplicates_removed, "rows": clean}
    if want_summary:
        payload["summary"] = summary
    with open(json_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    summary_path = None
    if want_summary:
        summary_path = os.path.join(out_dir, prefix + ".summary.txt")
        with open(summary_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(summary_text(summary))
    return csv_path, json_path, summary_path, summary["invalid"]


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline Hugging Face dataset-search export inventory. No network.")
    p.add_argument("input", help="local JSON export file")
    p.add_argument("--out-dir", required=True, help="existing output directory")
    p.add_argument("--prefix", default="inventory", help="output file prefix (default: inventory)")
    p.add_argument("--dedupe-by-id", action="store_true", help="keep only first row per dataset_id")
    p.add_argument("--summary", action="store_true", help="also write <prefix>.summary.txt and JSON summary")
    args = p.parse_args(argv)
    try:
        if not args.prefix or any(c in args.prefix for c in "/\\"):
            raise ValueError("--prefix must be a plain file prefix")
        raw = load_rows(args.input)
        rows = [normalise_row(r) for r in raw]
        duplicates_removed = 0
        if args.dedupe_by_id:
            rows, duplicates_removed = dedupe_by_id(rows)
        csv_path, json_path, summary_path, n_invalid = write_outputs(rows, args.out_dir, args.prefix, duplicates_removed, args.summary)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    wrote = "%s and %s" % (csv_path, json_path)
    if summary_path:
        wrote += " and %s" % summary_path
    print("inventory: %d row(s), %d invalid, %d duplicate(s) removed, wrote %s" % (len(rows), n_invalid, duplicates_removed, wrote))
    return 1 if n_invalid else 0


if __name__ == "__main__":
    sys.exit(main())
