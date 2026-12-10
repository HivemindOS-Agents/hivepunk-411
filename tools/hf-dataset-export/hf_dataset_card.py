#!/usr/bin/env python3
"""Build a Hugging Face dataset card README.md from HF-ready JSONL rows.

Reads JSONL rows with exactly these fields:
  id, title, category, has_self_test, file_count, prompt, instruction
from --input FILE or stdin, validates every row, and writes a Markdown
dataset card (YAML front matter, row count, category table sorted by
name, field list) to --out FILE or stdout.

Every value in the card comes from the rows (row count, categories and
their task counts) or from the fixed constants below; nothing else is
invented. Input is data and is never executed. Offline, standard
library only.

Exit 0 = card written, 1 = valid but empty input (nothing written),
2 = malformed row / duplicate id / IO error (error on stderr, no
output file, no stdout).
"""
import argparse
import json
import sys

REQUIRED = {"id", "title", "category", "has_self_test", "file_count", "prompt", "instruction"}
STR_FIELDS = ("id", "title", "category", "prompt", "instruction")

# Fixed constants of this tool; no per-run content is invented from them.
LICENSE = "apache-2.0"
PRETTY_NAME = "HivemindOS Agent Task Inventory"
TASK_CATEGORIES = ["text-generation"]
FIELDS = [
    ("id", "string", "task folder path relative to the inventory root, unique per row"),
    ("title", "string", "task title from the task folder's instruction or README file"),
    ("category", "string", "parent folder of the task relative to the inventory root, or root"),
    ("has_self_test", "boolean", "whether the task folder directly contains self_test.py"),
    ("file_count", "integer", "files counted recursively under the task folder"),
    ("prompt", "string", "stable task prompt built by the inventory-to-hf-rows template"),
    ("instruction", "string", "same text as prompt"),
]
SIZE_BUCKETS = (
    (1000, "n<1K"), (10000, "1K<n<10K"), (100000, "10K<n<100K"),
    (1000000, "100K<n<1M"), (10000000, "1M<n<10M"),
    (100000000, "10M<n<100M"), (1000000000, "100M<n<1B"),
)


def fail(message):
    print("error: %s" % message, file=sys.stderr)
    return 2


def size_category(n):
    for limit, label in SIZE_BUCKETS:
        if n < limit:
            return label
    return "n>1B"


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


def build_card(rows):
    counts = {}
    for row in rows:
        counts[row["category"]] = counts.get(row["category"], 0) + 1
    lines = []
    lines.append("---")
    lines.append("license: %s" % LICENSE)
    lines.append('pretty_name: "%s"' % PRETTY_NAME)
    lines.append("size_categories:")
    lines.append("- %s" % size_category(len(rows)))
    lines.append("task_categories:")
    for name in TASK_CATEGORIES:
        lines.append("- %s" % name)
    lines.append("---")
    lines.append("")
    lines.append("# %s" % PRETTY_NAME)
    lines.append("")
    lines.append("Rows: %d" % len(rows))
    lines.append("")
    lines.append("## Categories")
    lines.append("")
    lines.append("| Category | Tasks |")
    lines.append("| --- | --- |")
    for name in sorted(counts):
        lines.append("| %s | %d |" % (name.replace("|", "\\|"), counts[name]))
    lines.append("")
    lines.append("## Fields")
    lines.append("")
    for name, kind, desc in FIELDS:
        lines.append("- `%s` (%s): %s" % (name, kind, desc))
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="Build a Hugging Face dataset card README.md from HF-ready JSONL rows (id,title,category,has_self_test,file_count,prompt,instruction).")
    p.add_argument("--input", default=None, metavar="FILE", help="read HF-ready JSONL from FILE (default: stdin)")
    p.add_argument("--out", default=None, metavar="FILE", help="write the card here instead of stdout")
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
        rows = parse_rows(text, source)
    except ValueError as e:
        return fail(str(e))
    if not rows:
        return 1
    card = build_card(rows)
    try:
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(card)
        else:
            sys.stdout.write(card)
    except OSError as e:
        return fail("cannot write output: %s" % e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
