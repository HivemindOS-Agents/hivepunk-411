#!/usr/bin/env python3
"""Merge 2+ HF-ready JSONL files to canonical sorted rows.

Every non-blank line of every input is validated exactly as
the inventory-to-hf-rows schema: a JSON object with exactly
id,title,category,has_self_test,file_count,prompt,instruction;
non-empty strings for id/title/category/prompt/instruction;
boolean has_self_test; integer file_count >= 0 (bool
excluded); no extra fields; no duplicate ids within any
input or across all inputs. All validation happens fully,
in memory, before anything is written.

Canonical output: rows sorted by id, one JSON object per
line, keys sorted, to stdout or --out if given.

Exit 0 = ok with at least one row, 1 = valid but empty
(silent, no stdout, no --out created or truncated),
2 = malformed/IO/duplicate/missing input or fewer than
two --input flags (error: ... on stderr, no stdout).
Offline, standard library only. Input is data, never executed.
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


def parse_rows(text, source, seen):
    rows = []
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


def load_merge(paths):
    merged = []
    seen = set()
    for path in paths:
        if not os.path.exists(path):
            raise ValueError("input does not exist: %s" % path)
        if not os.path.isfile(path):
            raise ValueError("input is not a file: %s" % path)
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
        except OSError as e:
            raise ValueError("cannot read input %s: %s" % (path, e))
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as e:
            raise ValueError("input %s is not valid UTF-8: %s" % (path, e))
        merged.extend(parse_rows(text, path, seen))
    merged.sort(key=lambda r: r["id"])
    return merged


def canonical(rows):
    return "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)


def main(argv=None):
    p = argparse.ArgumentParser(description="Validate 2+ HF-ready JSONL files (inventory-to-hf-rows schema), reject duplicate ids across all inputs, and output canonical rows sorted by id with sorted JSON keys, to stdout or --out.")
    p.add_argument("--input", required=True, action="append", metavar="FILE", help="HF-ready JSONL file to merge (repeatable, at least two required)")
    p.add_argument("--out", metavar="FILE", help="write canonical merged JSONL to this file instead of stdout")
    args = p.parse_args(argv)
    if len(args.input) < 2:
        return fail("at least two --input files are required")
    try:
        rows = load_merge(args.input)
    except ValueError as e:
        return fail(str(e))
    if not rows:
        return 1
    text = canonical(rows)
    if args.out is None:
        sys.stdout.write(text)
        return 0
    try:
        with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    except OSError as e:
        return fail("cannot write out: %s" % e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
