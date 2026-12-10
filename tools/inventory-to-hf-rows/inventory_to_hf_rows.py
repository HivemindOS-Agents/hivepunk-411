#!/usr/bin/env python3
"""Convert inventory JSONL rows to HF-ready JSONL rows.

Input rows (JSONL, one object per line):
  id (str), title (str), category (str), has_self_test (bool),
  file_count (int >= 0)
Output rows (sorted by id, keys sorted): the same fields plus
  prompt and instruction, both built by one stable template from
  the row's own values only (no invented content):
  "Describe task <id>: <title> [category: <category>; has_self_test: <true|false>; file_count: <n>]"

Read from --input FILE or stdin; write to --out FILE or stdout.
Blank lines are ignored. Offline, standard library only.
Input is data and is never executed.

Exit 0 = rows emitted, 1 = valid but empty input (empty output),
2 = malformed JSONL / missing or extra fields / wrong types /
duplicate id / IO error (error on stderr, no output file, no stdout).
"""
import argparse
import json
import sys

REQUIRED = {"id", "title", "category", "has_self_test", "file_count"}
TEMPLATE = "Describe task {id}: {title} [category: {category}; has_self_test: {has_self_test}; file_count: {file_count}]"


def fail(message):
    print("error: %s" % message, file=sys.stderr)
    return 2


def convert(text, source):
    rows = []
    seen = set()
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError as e:
            raise ValueError("%s line %d is not valid JSON: %s" % (source, lineno, e))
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
        for field in ("id", "title", "category"):
            if not isinstance(obj[field], str) or not obj[field]:
                raise ValueError("%s line %d: %s must be a non-empty string" % (source, lineno, field))
        if not isinstance(obj["has_self_test"], bool):
            raise ValueError("%s line %d: has_self_test must be a boolean" % (source, lineno))
        if not isinstance(obj["file_count"], int) or isinstance(obj["file_count"], bool) or obj["file_count"] < 0:
            raise ValueError("%s line %d: file_count must be an integer >= 0" % (source, lineno))
        if obj["id"] in seen:
            raise ValueError("%s line %d: duplicate id: %s" % (source, lineno, obj["id"]))
        seen.add(obj["id"])
        prompt = TEMPLATE.format(
            id=obj["id"], title=obj["title"], category=obj["category"],
            has_self_test="true" if obj["has_self_test"] else "false",
            file_count=obj["file_count"])
        rows.append({
            "category": obj["category"],
            "file_count": obj["file_count"],
            "has_self_test": obj["has_self_test"],
            "id": obj["id"],
            "instruction": prompt,
            "prompt": prompt,
            "title": obj["title"],
        })
    rows.sort(key=lambda r: r["id"])
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description="Convert inventory JSONL rows (id,title,category,has_self_test,file_count) to sorted-key HF-ready JSONL rows with a stable prompt/instruction field templated from title/category.")
    p.add_argument("--input", default=None, metavar="FILE", help="read inventory JSONL from FILE (default: stdin)")
    p.add_argument("--out", default=None, metavar="FILE", help="write HF-ready JSONL here instead of stdout")
    args = p.parse_args(argv)
    source = args.input if args.input else "<stdin>"
    try:
        if args.input:
            with open(args.input, encoding="utf-8") as fh:
                text = fh.read()
        else:
            text = sys.stdin.read()
    except (OSError, UnicodeDecodeError) as e:
        return fail("cannot read input: %s" % e)
    try:
        rows = convert(text, source)
    except ValueError as e:
        return fail(str(e))
    out_text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    try:
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(out_text)
        else:
            sys.stdout.write(out_text)
    except OSError as e:
        return fail("cannot write output: %s" % e)
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
