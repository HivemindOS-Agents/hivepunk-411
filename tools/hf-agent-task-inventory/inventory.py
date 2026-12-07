#!/usr/bin/env python3
"""Offline inventory of a local Hugging Face dataset-search JSON export.
No network; input files are data and are never executed.
"""
import argparse
import csv
import hashlib
import json
import os
import sys

COLUMNS = ["dataset_id", "task", "pipeline_tag", "downloads", "likes", "last_modified", "author", "missing_fields", "source_file", "source_sha256"]
DATA_FIELDS = ["dataset_id", "task", "pipeline_tag", "downloads", "likes", "last_modified", "author"]
# Emission order for missing_fields, as required by examples/ and self_test.py:
# this is NOT COLUMNS order (downloads/likes come last here).
MISSING_ORDER = ["dataset_id", "task", "pipeline_tag", "last_modified", "author", "downloads", "likes"]
UNKNOWN = "UNKNOWN"

ALIASES = {
    "dataset_id": ("dataset_id", "id", "name", "datasetId"),
    "task": ("task", "task_categories", "task_category", "taskCategories", "category"),
    "pipeline_tag": ("pipeline_tag", "pipelineTag", "pipeline"),
    "downloads": ("downloads", "download_count", "downloadCount", "downloads_count"),
    "likes": ("likes", "like_count", "likeCount"),
    "last_modified": ("last_modified", "lastModified", "last_modified_at", "modified"),
    "author": ("author", "owner", "user"),
}

def _get(raw, field):
    for key in ALIASES[field]:
        if key in raw:
            return raw[key]
    return None

def _string_value(v):
    if v is None or isinstance(v, bool):
        return UNKNOWN
    if isinstance(v, list):
        parts = []
        for item in v:
            if isinstance(item, str) and item.strip():
                parts.append(item.strip())
            elif isinstance(item, (int, float)) and not isinstance(item, bool):
                parts.append(str(item))
        return ";".join(parts) if parts else UNKNOWN
    if isinstance(v, dict):
        # e.g. author as {"user": "x"} / {"name": "x"}
        for k in ("user", "name", "id", "author"):
            if isinstance(v.get(k), str) and v[k].strip():
                return v[k].strip()
        return UNKNOWN
    if isinstance(v, str):
        return v.strip() if v.strip() else UNKNOWN
    if isinstance(v, (int, float)):
        return str(v)
    return UNKNOWN

def _count_value(v):
    if v is None or isinstance(v, bool):
        return UNKNOWN
    if isinstance(v, int):
        return v if v >= 0 else UNKNOWN
    if isinstance(v, float):
        return int(v) if v >= 0 and float(v).is_integer() else UNKNOWN
    if isinstance(v, str):
        s = v.strip()
        if not s:
            return UNKNOWN
        try:
            n = int(s)
        except ValueError:
            try:
                f = float(s)
            except ValueError:
                return UNKNOWN
            return int(f) if f >= 0 and float(f).is_integer() else UNKNOWN
        return n if n >= 0 else UNKNOWN
    return UNKNOWN

def normalise_row(raw):
    if not isinstance(raw, dict):
        raw = {}
    row = {}
    for f in DATA_FIELDS:
        v = _get(raw, f)
        row[f] = _count_value(v) if f in ("downloads", "likes") else _string_value(v)
    row["missing_fields"] = ";".join(f for f in MISSING_ORDER if row[f] == UNKNOWN)
    row["source_file"] = UNKNOWN
    row["source_sha256"] = UNKNOWN
    return {c: row[c] for c in COLUMNS}

def attach_provenance(rows, source_file, source_sha256):
    out = []
    for r in rows:
        d = dict(r)
        d["source_file"] = source_file
        d["source_sha256"] = source_sha256
        out.append({c: d.get(c, UNKNOWN) for c in COLUMNS})
    return out

def _is_valid(row):
    return isinstance(row.get("dataset_id"), str) and row["dataset_id"] != UNKNOWN and bool(row["dataset_id"].strip()) and not any(c.isspace() for c in row["dataset_id"])

def _sort_key_factory(sort_by):
    def key(item):
        idx, row = item
        if sort_by == "dataset_id":
            return (row["dataset_id"], idx)
        val = row[sort_by]
        # downloads/likes descending, UNKNOWN last, tie-break dataset_id asc, stable
        return (0, -val, row["dataset_id"], idx) if isinstance(val, int) else (1, 0, row["dataset_id"], idx)
    return key

def main(argv=None):
    p = argparse.ArgumentParser(description="Offline inventory of a local dataset-search JSON export.")
    p.add_argument("input", metavar="INPUT.json")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--prefix", default="inventory")
    p.add_argument("--filter-task", default=None)
    p.add_argument("--sort-by", choices=["downloads", "likes", "dataset_id"], default=None)
    p.add_argument("--dedupe-by-id", action="store_true")
    p.add_argument("--summary", action="store_true")
    p.add_argument("--dataset-card", action="store_true")
    args = p.parse_args(argv)
    if args.filter_task is not None and not str(args.filter_task).strip():
        p.error("--filter-task must not be empty")
    try:
        with open(args.input, "rb") as fh:
            raw_bytes = fh.read()
    except OSError as e:
        print("error: cannot read input: %s" % e, file=sys.stderr)
        return 2
    sha = hashlib.sha256(raw_bytes).hexdigest()
    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except Exception as e:
        print("error: invalid JSON: %s" % e, file=sys.stderr)
        return 2
    if isinstance(data, dict) and isinstance(data.get("rows"), list):
        items = data["rows"]
    elif isinstance(data, list):
        items = data
    else:
        print("error: input must be a JSON list", file=sys.stderr)
        return 2
    source_file = os.path.basename(args.input)
    rows = attach_provenance([normalise_row(r) for r in items], source_file, sha)
    total = len(rows)
    if args.filter_task is not None:
        rows = [r for r in rows if r["task"] == args.filter_task]
    duplicates_removed = 0
    if args.dedupe_by_id:
        seen, kept = set(), []
        for r in rows:
            if r["dataset_id"] in seen:
                duplicates_removed += 1
            else:
                seen.add(r["dataset_id"]); kept.append(r)
        rows = kept
    if args.sort_by:
        rows = [r for _, r in sorted(enumerate(rows), key=_sort_key_factory(args.sort_by))]
    valid = sum(1 for r in rows if _is_valid(r))
    invalid = len(rows) - valid
    os.makedirs(args.out_dir, exist_ok=True)
    csv_path = os.path.join(args.out_dir, args.prefix + ".csv")
    json_path = os.path.join(args.out_dir, args.prefix + ".json")
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        for r in rows: w.writerow(r)
    payload = {"count": len(rows), "valid": valid, "invalid": invalid, "duplicates_removed": duplicates_removed, "source_file": source_file, "source_sha256": sha, "rows": rows}
    unknown_tallies = {f: sum(1 for r in rows if r[f] == UNKNOWN) for f in DATA_FIELDS}
    summary = {"count": len(rows), "valid": valid, "invalid": invalid, "duplicates_removed": duplicates_removed, "unknown_tallies": unknown_tallies, "source_file": source_file, "source_sha256": sha}
    if args.summary:
        payload["summary"] = summary
        with open(os.path.join(args.out_dir, args.prefix + ".summary.txt"), "w", encoding="utf-8") as fh:
            fh.write("count: %d\nvalid: %d\ninvalid: %d\nduplicates_removed: %d\nsource_file: %s\nsource_sha256: %s\n" % (len(rows), valid, invalid, duplicates_removed, source_file, sha))
            for f in DATA_FIELDS:
                fh.write("unknown_%s: %d\n" % (f, unknown_tallies[f]))
    if args.dataset_card:
        lines = ["# Dataset card", "", "count: %d" % len(rows), "valid: %d" % valid, "invalid: %d" % invalid, "duplicates_removed: %d" % duplicates_removed, "source_file: %s" % source_file, "source_sha256: %s" % sha, "", "Columns: " + ", ".join(COLUMNS), "", "UNKNOWN tallies:"]
        for f in DATA_FIELDS: lines.append("- %s: %d" % (f, unknown_tallies[f]))
        lines += ["", "Untested against the live Hugging Face API: this tool reads only a local export, and live response field names were not confirmed. UNKNOWN means no usable value in the export; it is not a measured zero."]
        with open(os.path.join(args.out_dir, args.prefix + ".dataset-card.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    with open(json_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, sort_keys=True, indent=2); fh.write("\n")
    return 1 if invalid else 0

if __name__ == "__main__":
    sys.exit(main())
