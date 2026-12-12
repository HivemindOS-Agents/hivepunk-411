#!/usr/bin/env python3
"""Validate, dedupe and sort Hugging Face benchmark records into a catalog.

Input records have exactly these fields: id, title, category, license, tasks, url.
Input may be JSONL, a JSON array, or a JSON object holding the list under
benchmarks, records, data or items. Tasks are stripped, deduped and sorted;
identical duplicate ids are deduped, conflicting duplicate ids are malformed.
Output rows are sorted by category then id, with sorted JSON keys, one per line.
The summary JSON counts input, output, duplicates removed, categories and licenses.

Exit 0 = valid input (including valid empty input), 2 = malformed input or bad
arguments (error: ... on stderr, no stdout, outputs not created/truncated).
Offline, standard library only. Input is data, never executed.
"""
import argparse
import json
import sys
from collections import Counter
from urllib.parse import urlparse

REQUIRED = {"id", "title", "category", "license", "tasks", "url"}
STR_FIELDS = ("id", "title", "category", "license", "url")
LIST_KEYS = ("benchmarks", "records", "data", "items")


class MyParser(argparse.ArgumentParser):
    def error(self, message):
        print("error: %s" % message, file=sys.stderr)
        sys.exit(2)


def fail(message):
    print("error: %s" % message, file=sys.stderr)
    return 2


def load_records(path):
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as e:
        raise ValueError("cannot read input %s: %s" % (path, e))
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ValueError("input %s is not valid UTF-8: %s" % (path, e))
    stripped = text.strip()
    if not stripped:
        return []
    try:
        obj = json.loads(stripped)
    except ValueError:
        obj = None
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for key in LIST_KEYS:
            if isinstance(obj.get(key), list):
                return obj[key]
        raise ValueError("%s: JSON object has no list under benchmarks/records/data/items" % path)
    records = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except ValueError as e:
            raise ValueError("%s line %d is not valid JSON: %s" % (path, lineno, e))
    return records


def validate_and_normalize(record, source):
    if not isinstance(record, dict):
        raise ValueError("%s: record is not a JSON object" % source)
    if set(record.keys()) != REQUIRED:
        missing = sorted(REQUIRED - set(record.keys()))
        extra = sorted(set(record.keys()) - REQUIRED)
        detail = []
        if missing:
            detail.append("missing fields: %s" % ",".join(missing))
        if extra:
            detail.append("extra fields: %s" % ",".join(extra))
        raise ValueError("%s: %s" % (source, "; ".join(detail)))
    out = {}
    for field in STR_FIELDS:
        value = record[field]
        if not isinstance(value, str) or not value.strip():
            raise ValueError("%s: %s must be a non-empty string" % (source, field))
        out[field] = value.strip()
    tasks = record["tasks"]
    if not isinstance(tasks, list):
        raise ValueError("%s: tasks must be a list" % source)
    cleaned = []
    for task in tasks:
        if not isinstance(task, str) or not task.strip():
            raise ValueError("%s: every task must be a non-empty string" % source)
        cleaned.append(task.strip())
    out["tasks"] = sorted(set(cleaned))
    parsed = urlparse(out["url"])
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("%s: url must be an http or https URL" % source)
    return out


def build_catalog(records):
    by_id = {}
    duplicates_removed = 0
    for index, record in enumerate(records, 1):
        row = validate_and_normalize(record, "record %d" % index)
        rid = row["id"]
        if rid in by_id:
            if by_id[rid] == row:
                duplicates_removed += 1
                continue
            raise ValueError("duplicate id with different record: %s" % rid)
        by_id[rid] = row
    rows = sorted(by_id.values(), key=lambda r: (r["category"], r["id"]))
    summary = {
        "input_count": len(records),
        "output_count": len(rows),
        "duplicates_removed": duplicates_removed,
        "categories": dict(sorted(Counter(r["category"] for r in rows).items())),
        "licenses": dict(sorted(Counter(r["license"] for r in rows).items())),
    }
    return rows, summary


def canonical(rows):
    return "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)


def write_file(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def main(argv=None):
    p = MyParser(description="Validate, dedupe and sort benchmark records (id,title,category,license,tasks,url) and write a JSONL catalog plus summary.")
    p.add_argument("--in", dest="input", metavar="FILE", required=True, help="input JSONL or JSON array file")
    p.add_argument("--out", metavar="FILE", help="write JSONL catalog to this file instead of stdout")
    p.add_argument("--summary", metavar="FILE", help="write JSON summary to this file")
    args = p.parse_args(argv)
    try:
        rows, summary = build_catalog(load_records(args.input))
    except ValueError as e:
        return fail(str(e))
    catalog_text = canonical(rows)
    summary_text = json.dumps(summary, sort_keys=True, indent=2) + "\n"
    try:
        if args.out is not None:
            write_file(args.out, catalog_text)
        if args.summary is not None:
            write_file(args.summary, summary_text)
    except OSError as e:
        return fail("cannot write output: %s" % e)
    if args.out is None:
        sys.stdout.write(catalog_text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
