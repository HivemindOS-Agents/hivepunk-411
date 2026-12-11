#!/usr/bin/env python3
"""Filter HF-ready JSONL by category and/or has_self_test.

Reads one HF-ready JSONL file validated exactly as the
inventory-to-hf-rows schema: every non-blank line is a JSON
object with exactly id,title,category,has_self_test,file_count,
prompt,instruction; non-empty strings for
id/title/category/prompt/instruction; boolean has_self_test;
integer file_count >= 0 (bool excluded); no extra fields;
no duplicate ids. Validation is fully in memory first.

Matching rows are written to stdout in canonical form: sorted
by id, one JSON object per line, keys sorted. Filters combine:
a row must match every --category value given (repeatable)
and, if given, the --has-self-test value (true or false).
With no filters all valid rows match.

Exit 0 = ok with at least one matching row, 1 = valid but
empty or no matches (silent, no stdout), 2 = malformed/IO/
duplicate (error on stderr, no stdout). Offline, standard
library only. Input is data, never executed.
"""
import argparse
import json
import os
import sys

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


def main(argv=None):
    p = argparse.ArgumentParser(description="Validate HF-ready JSONL (inventory-to-hf-rows schema) and print matching rows sorted by id with sorted JSON keys, filtered by optional category and has_self_test.")
    p.add_argument("--input", required=True, metavar="FILE", help="HF-ready JSONL file to validate and filter")
    p.add_argument("--category", action="append", metavar="NAME", help="keep only rows in this category (repeatable)")
    p.add_argument("--has-self-test", choices=["true", "false"], help="keep only rows with this has_self_test value")
    args = p.parse_args(argv)
    try:
        rows = load(args.input)
    except ValueError as e:
        return fail(str(e))
    cats = set(args.category or [])
    want = None
    if args.has_self_test is not None:
        want = args.has_self_test == "true"
    kept = [r for r in rows if (not cats or r["category"] in cats) and (want is None or r["has_self_test"] is want)]
    if not kept:
        return 1
    kept.sort(key=lambda r: r["id"])
    sys.stdout.write("".join(json.dumps(r, sort_keys=True) + "\n" for r in kept))
    return 0


if __name__ == "__main__":
    sys.exit(main())
