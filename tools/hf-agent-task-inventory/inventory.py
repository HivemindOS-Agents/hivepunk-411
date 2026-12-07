#!/usr/bin/env python3
"""Offline inventory of a local Hugging Face dataset-search JSON export (v4).

Reads JSON only from a local file (no network, no live API call).
Accepts a top-level list of rows, or an object with a list under
'datasets', 'items' or 'results'. Each row is normalised to:
  dataset_id, task, pipeline_tag, downloads, likes, last_modified,
  author, missing_fields, source_file, source_sha256
Missing or blank fields are labelled UNKNOWN. Invalid rows are still
written and make the exit code 1.

source_file is the basename of the export read; source_sha256 is the
SHA-256 of that file's exact bytes.

Flags:
  --dedupe-by-id   keep first row per dataset_id
  --summary        also write <prefix>.summary.txt (and JSON summary)
  --dataset-card   also write <prefix>.dataset-card.md
  --filter-task T  keep only rows whose normalised task == T
                   (exact, case-sensitive)
  --sort-by KEY    sort output rows by downloads, likes or dataset_id
                   (deterministic; UNKNOWN last for the sorted column)

Processing order: filter, then dedupe, then sort. Summary/card/JSON
counts therefore describe the rows actually written.

Sort order: downloads/likes descending, dataset_id ascending; ties
are broken by dataset_id ascending and then by original order
(stable sort), so repeated runs on the same input give the same
output. UNKNOWN in the sorted column always sorts last.

Usage:
  python3 inventory.py INPUT.json --out-dir DIR [--prefix P]
Exit 0 = all rows valid, 1 = some invalid, 2 = unreadable/usage.
Input files are data, never executed. No network.
"""
import argparse
import csv
import hashlib
import json
import os
import sys

UNKNOWN = "UNKNOWN"
FIELD_COLUMNS = ["dataset_id", "task", "pipeline_tag", "downloads", "likes", "last_modified", "author"]
PROVENANCE = ["source_file", "source_sha256"]
COLUMNS = FIELD_COLUMNS + ["missing_fields"] + PROVENANCE
SORT_KEYS = ("downloads", "likes", "dataset_id")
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
        out = {c: UNKNOWN for c in FIELD_COLUMNS}
        out["missing_fields"] = ";".join(FIELD_COLUMNS)
        out["_errors"] = errors
        return out
    out = {}
    missing = []
    for col in ("dataset_id", "task", "pipeline_tag", "last_modified", "author"):
        val, present = _first(row, ALIASES[col])
        out[col] = _stringify(val) if present else UNKNOWN
        if out[col] == UNKNOWN:
            missing.append(col)
    for col in ("downloads", "likes"):
        val, present = _first(row, ALIASES[col])
        if present and isinstance(val, (int, float)) and not isinstance(val, bool) and val >= 0 and float(val).is_integer():
            out[col] = int(val)
        else:
            out[col] = UNKNOWN
            missing.append(col)
    ordered = {c: out[c] for c in FIELD_COLUMNS}
    ordered["missing_fields"] = ";".join(missing)
    ordered["_errors"] = errors
    return ordered


def attach_provenance(rows, source_file, source_sha256):
    for r in rows:
        r["source_file"] = source_file
        r["source_sha256"] = source_sha256
    return rows


def dedupe_by_id(rows):
    seen, kept, removed = set(), [], 0
    for r in rows:
        key = r.get("dataset_id", UNKNOWN)
        if key in seen:
            removed += 1
            continue
        seen.add(key)
        kept.append(r)
    return kept, removed


def filter_task(rows, tag):
    """Keep only rows whose normalised task exactly equals tag."""
    return [r for r in rows if r.get("task", UNKNOWN) == tag]


def sort_rows(rows, sort_by):
    """Deterministic sort; UNKNOWN last for the sorted column."""
    if sort_by not in SORT_KEYS:
        raise ValueError("--sort-by must be one of: %s" % ", ".join(SORT_KEYS))
    def key(r):
        val = r.get(sort_by, UNKNOWN)
        is_unknown = 1 if val == UNKNOWN else 0
        ds = r.get("dataset_id", UNKNOWN)
        ds = ds if isinstance(ds, str) else UNKNOWN
        if sort_by == "dataset_id":
            return (is_unknown, ds if not is_unknown else "", "")
        numeric = -val if not is_unknown and isinstance(val, (int, float)) else 0
        return (is_unknown, numeric, ds)
    return sorted(rows, key=key)


def build_summary(rows, duplicates_removed):
    invalid = [r for r in rows if r.get("_errors")]
    unknown = {c: sum(1 for r in rows if r.get(c) == UNKNOWN) for c in FIELD_COLUMNS}
    return {"count": len(rows), "valid": len(rows) - len(invalid), "invalid": len(invalid),
            "duplicates_removed": duplicates_removed, "unknown": unknown}


def summary_text(summary):
    lines = ["count: %d" % summary["count"], "valid: %d" % summary["valid"],
             "invalid: %d" % summary["invalid"], "duplicates_removed: %d" % summary["duplicates_removed"]]
    for col in FIELD_COLUMNS:
        lines.append("unknown_%s: %d" % (col, summary["unknown"][col]))
    return "\n".join(lines) + "\n"


def dataset_card(summary, source_file, source_sha256):
    """README.md-style card text for the inventory output."""
    lines = [
        "# Inventory of Hugging Face dataset-search export",
        "",
        "WARNING: untested against the live Hugging Face API. This card describes a",
        "local export read offline; field aliases were not confirmed against a real",
        "live response.",
        "",
        "## Source",
        "- source_file: %s" % source_file,
        "- source_sha256: %s" % source_sha256,
        "",
        "## Size",
        "- rows: %d" % summary["count"],
        "- valid: %d" % summary["valid"],
        "- invalid: %d" % summary["invalid"],
        "- duplicates_removed: %d" % summary["duplicates_removed"],
        "",
        "## Columns",
    ]
    lines += ["- %s" % c for c in COLUMNS]
    lines += ["", "## UNKNOWN tallies (missing or unusable values)"]
    lines += ["- unknown_%s: %d" % (c, summary["unknown"][c]) for c in FIELD_COLUMNS]
    lines += ["", "UNKNOWN means the export had no usable value; it is not a measured zero."]
    return "\n".join(lines) + "\n"


def load_rows(path):
    """Return (rows, source_file basename, sha256 hex of the bytes read)."""
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        raise ValueError("cannot read %r: %s" % (path, exc))
    digest = hashlib.sha256(raw).hexdigest()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid JSON in %r: %s" % (path, exc))
    name = os.path.basename(path)
    if isinstance(data, list):
        return data, name, digest
    if isinstance(data, dict):
        for key in LIST_KEYS:
            if isinstance(data.get(key), list):
                return data[key], name, digest
        return [data], name, digest
    raise ValueError("top level must be a list or an object containing a list")


def write_outputs(rows, out_dir, prefix, duplicates_removed=0, want_summary=False,
                  source_file=UNKNOWN, source_sha256=UNKNOWN):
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
    payload = {"count": summary["count"], "valid": summary["valid"], "invalid": summary["invalid"],
               "duplicates_removed": duplicates_removed, "source_file": source_file,
               "source_sha256": source_sha256, "rows": [{c: r[c] for c in COLUMNS} for r in rows]}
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


def write_card(rows, out_dir, prefix, duplicates_removed, source_file, source_sha256):
    path = os.path.join(out_dir, prefix + ".dataset-card.md")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(dataset_card(build_summary(rows, duplicates_removed), source_file, source_sha256))
    return path


def main(argv=None):
    p = argparse.ArgumentParser(description="Offline Hugging Face dataset-search export inventory. No network.")
    p.add_argument("input", help="local JSON export file")
    p.add_argument("--out-dir", required=True, help="existing output directory")
    p.add_argument("--prefix", default="inventory", help="output file prefix (default: inventory)")
    p.add_argument("--dedupe-by-id", action="store_true", help="keep only first row per dataset_id")
    p.add_argument("--summary", action="store_true", help="also write <prefix>.summary.txt and JSON summary")
    p.add_argument("--dataset-card", action="store_true", help="also write <prefix>.dataset-card.md")
    p.add_argument("--filter-task", metavar="TAG", default=None, help="keep only rows whose normalised task exactly equals TAG")
    p.add_argument("--sort-by", choices=SORT_KEYS, default=None, help="sort rows by downloads, likes or dataset_id (UNKNOWN last)")
    args = p.parse_args(argv)
    try:
        if not args.prefix or any(c in args.prefix for c in "/\\"):
            raise ValueError("--prefix must be a plain file prefix")
        if args.filter_task is not None and not args.filter_task.strip():
            raise ValueError("--filter-task must be a non-empty tag")
        raw, source_file, source_sha256 = load_rows(args.input)
        rows = attach_provenance([normalise_row(r) for r in raw], source_file, source_sha256)
        if args.filter_task is not None:
            rows = filter_task(rows, args.filter_task.strip())
        duplicates_removed = 0
        if args.dedupe_by_id:
            rows, duplicates_removed = dedupe_by_id(rows)
        if args.sort_by is not None:
            rows = sort_rows(rows, args.sort_by)
        csv_path, json_path, summary_path, n_invalid = write_outputs(
            rows, args.out_dir, args.prefix, duplicates_removed, args.summary, source_file, source_sha256)
        card_path = None
        if args.dataset_card:
            card_path = write_card(rows, args.out_dir, args.prefix, duplicates_removed, source_file, source_sha256)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    wrote = "%s and %s" % (csv_path, json_path)
    if summary_path:
        wrote += " and %s" % summary_path
    if card_path:
        wrote += " and %s" % card_path
    print("inventory: %d row(s), %d invalid, %d duplicate(s) removed, source %s sha256=%s, wrote %s"
          % (len(rows), n_invalid, duplicates_removed, source_file, source_sha256, wrote))
    return 1 if n_invalid else 0


if __name__ == "__main__":
    sys.exit(main())
