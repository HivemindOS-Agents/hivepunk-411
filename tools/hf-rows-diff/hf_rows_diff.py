#!/usr/bin/env python3
"""Diff two HF-ready JSONL files and print sorted-key JSON.

Both files are validated exactly as the inventory-to-hf-rows
schema: every non-blank line is a JSON object with exactly
id,title,category,has_self_test,file_count,prompt,instruction;
non-empty strings for id/title/category/prompt/instruction;
boolean has_self_test; integer file_count >= 0 (bool excluded);
no extra fields; no duplicate ids.

Output (stdout, sorted keys, indent 2) on success:
  {"added": {"count": N, "ids": [...]},
   "changed": {"count": N, "ids": [...]},
   "removed": {"count": N, "ids": [...]},
   "unchanged": {"count": N, "ids": [...]}}
added = ids only in --new; removed = ids only in --old;
changed = ids in both with any field differing;
unchanged = ids in both with all fields equal. Id lists sorted.

Exit 0 = ok, 1 = both files empty (silent, no output),
2 = malformed/IO/missing file (error on stderr, no stdout).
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


def parse_rows(text, source):
    rows = {}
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
        rows[obj["id"]] = obj
    return rows


def load(path, label):
    if not os.path.exists(path):
        raise ValueError("%s does not exist: %s" % (label, path))
    if not os.path.isfile(path):
        raise ValueError("%s is not a file: %s" % (label, path))
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as e:
        raise ValueError("cannot read %s: %s" % (label, e))
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ValueError("%s is not valid UTF-8: %s" % (label, e))
    return parse_rows(text, path)


def entry(ids):
    return {"count": len(ids), "ids": ids}


def main(argv=None):
    p = argparse.ArgumentParser(description="Diff two validated HF-ready JSONL files (--old and --new, inventory-to-hf-rows schema) and print sorted-key JSON with added/removed/changed/unchanged counts and sorted id lists; changed counts only ids in both files with any field differing.")
    p.add_argument("--old", required=True, metavar="FILE", help="old/base HF-ready JSONL file")
    p.add_argument("--new", required=True, metavar="FILE", help="new HF-ready JSONL file to compare against --old")
    args = p.parse_args(argv)
    try:
        old = load(args.old, "old")
        new = load(args.new, "new")
    except ValueError as e:
        return fail(str(e))
    if not old and not new:
        return 1
    old_ids = set(old)
    new_ids = set(new)
    both = old_ids & new_ids
    result = {
        "added": entry(sorted(new_ids - old_ids)),
        "changed": entry(sorted(i for i in both if old[i] != new[i])),
        "removed": entry(sorted(old_ids - new_ids)),
        "unchanged": entry(sorted(i for i in both if old[i] == new[i])),
    }
    sys.stdout.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
