#!/usr/bin/env python3
"""Offline self-test for hf-dataset-card. No network, no args.

Builds temp fixtures, runs the real CLI over a file and over
stdin, and compares the card byte-for-byte with a hardcoded
expected card. Runnable alone: python3 self_test.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "hf_dataset_card.py")
FAILS = []

ROWS = [
    {"id": "catA/task1", "title": "Alpha Task", "category": "catA",
     "has_self_test": True, "file_count": 3,
     "prompt": "Describe task catA/task1: Alpha Task [category: catA; has_self_test: true; file_count: 3]",
     "instruction": "Describe task catA/task1: Alpha Task [category: catA; has_self_test: true; file_count: 3]"},
    {"id": "catB/task2", "title": "Beta", "category": "catB",
     "has_self_test": False, "file_count": 1,
     "prompt": "Describe task catB/task2: Beta [category: catB; has_self_test: false; file_count: 1]",
     "instruction": "Describe task catB/task2: Beta [category: catB; has_self_test: false; file_count: 1]"},
    {"id": "top", "title": "Gamma", "category": "root",
     "has_self_test": True, "file_count": 0,
     "prompt": "Describe task top: Gamma [category: root; has_self_test: true; file_count: 0]",
     "instruction": "Describe task top: Gamma [category: root; has_self_test: true; file_count: 0]"},
]
INPUT_TEXT = "\n".join(json.dumps(r) for r in ROWS) + "\n\n"

FIELD_LINES = [
    "- `id` (string): task folder path relative to the inventory root, unique per row",
    "- `title` (string): task title from the task folder's instruction or README file",
    "- `category` (string): parent folder of the task relative to the inventory root, or root",
    "- `has_self_test` (boolean): whether the task folder directly contains self_test.py",
    "- `file_count` (integer): files counted recursively under the task folder",
    "- `prompt` (string): stable task prompt built by the inventory-to-hf-rows template",
    "- `instruction` (string): same text as prompt",
]
EXPECTED = "\n".join([
    "---",
    "license: apache-2.0",
    'pretty_name: "HivemindOS Agent Task Inventory"',
    "size_categories:",
    "- n<1K",
    "task_categories:",
    "- text-generation",
    "---",
    "",
    "# HivemindOS Agent Task Inventory",
    "",
    "Rows: 3",
    "",
    "## Categories",
    "",
    "| Category | Tasks |",
    "| --- | --- |",
    "| catA | 1 |",
    "| catB | 1 |",
    "| root | 1 |",
    "",
    "## Fields",
    "",
] + FIELD_LINES) + "\n"


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run(args, inp=None):
    return subprocess.run([sys.executable, CLI] + args, capture_output=True, text=True, input=inp)


def write(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(data)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def bad_case(tmp, name, text, use_file=True):
    out = os.path.join(tmp, name + ".card.md")
    if use_file:
        src = os.path.join(tmp, name + ".jsonl")
        write(src, text)
        r = run(["--input", src, "--out", out])
    else:
        r = run(["--out", out], inp=text)
    return (r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:")
            and not os.path.exists(out))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "hf_rows.jsonl")
        write(src, INPUT_TEXT)
        r = run(["--input", src])
        check("file input exits 0", r.returncode == 0)
        check("stdout card equals exact expected card", r.stdout == EXPECTED)
        r2 = run([], inp=INPUT_TEXT)
        check("stdin input exits 0 with exact card", r2.returncode == 0 and r2.stdout == EXPECTED)
        out = os.path.join(tmp, "README.md")
        r3 = run(["--input", src, "--out", out])
        check("--out exits 0 with empty stdout", r3.returncode == 0 and r3.stdout == "")
        check("--out file equals exact expected card", os.path.isfile(out) and read(out) == EXPECTED)
        empty_src = os.path.join(tmp, "empty.jsonl")
        write(empty_src, "\n\n")
        empty_out = os.path.join(tmp, "empty_card.md")
        r4 = run(["--input", empty_src, "--out", empty_out])
        check("valid empty input exits 1 writing nothing", r4.returncode == 1 and r4.stdout == "" and not os.path.exists(empty_out))
        check("valid empty stdin exits 1 writing nothing", run([], inp="").returncode == 1)
        check("malformed JSON exits 2 writing nothing", bad_case(tmp, "badjson", "not json\n"))
        check("non-object line exits 2 writing nothing", bad_case(tmp, "nonobj", "[1, 2]\n"))
        missing = dict(ROWS[0]); del missing["title"]
        check("missing field exits 2 writing nothing", bad_case(tmp, "missing", json.dumps(missing) + "\n"))
        extra = dict(ROWS[0]); extra["surprise"] = 1
        check("extra field exits 2 writing nothing", bad_case(tmp, "extra", json.dumps(extra) + "\n"))
        wrong = dict(ROWS[0]); wrong["has_self_test"] = 1
        check("wrong boolean exits 2 writing nothing", bad_case(tmp, "wrongbool", json.dumps(wrong) + "\n"))
        wrong2 = dict(ROWS[0]); wrong2["file_count"] = "3"
        check("wrong integer exits 2 writing nothing", bad_case(tmp, "wrongint", json.dumps(wrong2) + "\n"))
        wrong3 = dict(ROWS[0]); wrong3["prompt"] = ""
        check("empty string exits 2 writing nothing", bad_case(tmp, "emptystr", json.dumps(wrong3) + "\n"))
        check("duplicate id exits 2 writing nothing", bad_case(tmp, "dup", INPUT_TEXT + json.dumps(ROWS[0]) + "\n"))
        check("malformed stdin exits 2 writing nothing", bad_case(tmp, "badstdin", "{oops\n", use_file=False))
        no_out = os.path.join(tmp, "nope", "card.md")
        r5 = run(["--input", os.path.join(tmp, "absent.jsonl"), "--out", no_out])
        check("missing input file exits 2 writing nothing", r5.returncode == 2 and not os.path.exists(no_out))
        bad_out = os.path.join(tmp, "is_a_dir")
        os.mkdir(bad_out)
        check("unwritable --out exits 2", run(["--input", src, "--out", bad_out]).returncode == 2)
    schema_path = os.path.join(HERE, "schema.json")
    required = {"id", "title", "category", "has_self_test", "file_count", "prompt", "instruction"}
    ok_schema = False
    if os.path.isfile(schema_path):
        try:
            schema = json.loads(read(schema_path))
            ok_schema = (set(schema.get("required", [])) == required
                         and set(schema.get("properties", {}).keys()) == required
                         and schema.get("additionalProperties") is False)
        except ValueError:
            ok_schema = False
    check("schema.json matches accepted fields", ok_schema)
    help_text = run(["--help"]).stdout
    readme = read(os.path.join(HERE, "README.md"))
    flags = set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", readme))
    check("README mentions flags", len(flags) >= 2)
    check("every README flag is in --help", all(f in help_text for f in flags))
    check("README says untested", "untested" in readme.lower())
    check("README documents exit 1 and exit 2", "Exit codes" in readme and "1 input" in readme and "2 malformed" in readme)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
