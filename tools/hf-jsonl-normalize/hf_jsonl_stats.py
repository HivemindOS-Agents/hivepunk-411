#!/usr/bin/env python3
"""Print summary stats for HF-ready JSONL.

Reads one HF-ready JSONL file validated exactly as the
inventory-to-hf-rows schema: every non-blank line is a JSON
object with exactly id,title,category,has_self_test,file_count,
prompt,instruction; non-empty strings for
id/title/category/prompt/instruction; boolean has_self_test;
integer file_count >= 0 (bool excluded); no extra fields;
no duplicate ids.

Output (stdout, sorted keys, indent 2) on success:
  {"categories": {"<category>": N, ...},
   "file_count": {"max": N, "min": N, "sum": N},
   "has_self_test": {"false": N, "true": N},
   "rows": N}
Per-category counts are sorted by category name. When there
are 0 rows the tool exits 1 silently instead of emitting
stats, so file_count is never null on stdout.

Exit 0 = ok, 1 = valid but empty (no rows; silent, no stdout),
2 = malformed/IO/duplicate (error on stderr, no stdout).
Offline, standard library only. Input is data, never executed.
"""
import argparse
import json
import os
import sys
from collections import Counter

REQUIRED = {"id", "title", "category", "has_self_test", "file_count", "prompt", "instruction"}
STR_FIELDS = ("id", "title", "category", "prompt", "instruction")


def fail(message):
    print("error: %s" % message, file=sys.stderr)
    return 2


def validate_row(obj, source, lineno):
    if not isinstance(obj, dict):
        raise ValueError("%s line %d is not a JSON object" % (source, lineno))
    if set(obj.keys()) != REQUIRED:
        missing = sorted(REQUIRED - set(obj.keys()))
        extra = sorted(set(obj.keys()) - REQUIRED)
        detail = []
        if missing:
            detail.append("missing fields: %s" % ",".join(missing))
        if extra:
            detail.append("extra fields: %s" % ",".join(extra))
        raise ValueError("%s line %d: %s" % (source, lineno, "; ".join(detail)))
    for field in STR_FIELDS:
        if not isinstance(obj[field], str) or not obj[field]:
            raise ValueError("%s line %d: %s must be a non-empty string" % (source, lineno, field))
    if not isinstance(obj["has_self_test"], bool):
        raise ValueError("%s line %d: has_self_test must be a boolean" % (source, lineno))
    if not isinstance(obj["file_count"], int) or isinstance(obj["file_count"], bool) or obj["file_count"] < 0:
        raise ValueError("%s line %d: file_count must be an integer >= 0" % (source, lineno))


def parse_rows(text, source):
    rows = []
    seen = set()
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError as e:
            raise ValueError("%s line %d is not valid JSON: %s" % (source, lineno, e))
        validate_row(obj, source, lineno)
        if obj["id"] in seen:
            raise ValueError("%s line %d: duplicate id: %s" % (source, lineno, obj["id"]))
        seen.add(obj["id"])
        rows.append(obj)
    return rows


def load(path):
    if not os.path.exists(path):
        raise ValueError("input does not exist: %s" % path)
    if not os.path.isfile(path):
        raise ValueError("input is not a file: %s" % path)
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as e:
        raise ValueError("cannot read input: %s" % e)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ValueError("input is not valid UTF-8: %s" % e)
    return parse_rows(text, path)


def stats(rows):
    counts = Counter(r["file_count"] for r in rows)
    file_counts = [r["file_count"] for r in rows]
    return {
        "categories": dict(sorted(Counter(r["category"] for r in rows).items())),
        "file_count": {
            "max": max(file_counts),
            "min": min(file_counts),
            "sum": sum(file_counts),
        },
        "has_self_test": {
            "false": sum(1 for r in rows if not r["has_self_test"]),
            "true": sum(1 for r in rows if r["has_self_test"]),
        },
        "rows": len(rows),
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Validate HF-ready JSONL (inventory-to-hf-rows schema) and print sorted-key JSON summary stats to stdout: rows, per-category counts, has_self_test true/false counts, and file_count min/max/sum.")
    p.add_argument("--input", required=True, metavar="FILE", help="HF-ready JSONL file to validate and summarize")
    args = p.parse_args(argv)
    try:
        rows = load(args.input)
    except ValueError as e:
        return fail(str(e))
    if not rows:
        return 1
    sys.stdout.write(json.dumps(stats(rows), sort_keys=True, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
