#!/usr/bin/env python3
"""Offline self-test for hf-jsonl-stats. No network, no args.

Builds temp fixtures, runs the real CLI, compares exact
stdout text. Runnable alone: python3 self_test.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "hf_jsonl_stats.py")
FAILS = []


def row(rid, category="cat", file_count=1, has_self_test=True):
    return {
        "id": rid,
        "title": "Title " + rid,
        "category": category,
        "has_self_test": has_self_test,
        "file_count": file_count,
        "prompt": "Prompt " + rid,
        "instruction": "Instruction " + rid,
    }


MIXED_ROWS = [
    row("a", category="alpha", file_count=0, has_self_test=True),
    row("b", category="beta", file_count=5, has_self_test=False),
    row("c", category="alpha", file_count=3, has_self_test=True),
]

EXPECTED_MIXED = (
    '{\n'
    '  "categories": {\n'
    '    "alpha": 2,\n'
    '    "beta": 1\n'
    '  },\n'
    '  "file_count": {\n'
    '    "max": 5,\n'
    '    "min": 0,\n'
    '    "sum": 8\n'
    '  },\n'
    '  "has_self_test": {\n'
    '    "false": 1,\n'
    '    "true": 2\n'
    '  },\n'
    '  "rows": 3\n'
    '}\n'
)

EXPECTED_SINGLE = (
    '{\n'
    '  "categories": {\n'
    '    "cat": 1\n'
    '  },\n'
    '  "file_count": {\n'
    '    "max": 1,\n'
    '    "min": 1,\n'
    '    "sum": 1\n'
    '  },\n'
    '  "has_self_test": {\n'
    '    "false": 0,\n'
    '    "true": 1\n'
    '  },\n'
    '  "rows": 1\n'
    '}\n'
)


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run(inp):
    return subprocess.run([sys.executable, CLI, "--input", inp], capture_output=True, text=True)


def write(path, data):
    with open(path, "wb") as fh:
        fh.write(data)


def to_bytes(rows):
    return ("".join(json.dumps(r) + "\n" for r in rows)).encode("utf-8")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        def case(name, data):
            d = os.path.join(tmp, name); os.makedirs(d)
            p = os.path.join(d, "in.jsonl")
            if data is not None:
                write(p, data)
            return p
        p = case("mixed", to_bytes(MIXED_ROWS))
        r = run(p)
        check("mixed exits 0 with exact stats stdout", r.returncode == 0 and r.stderr == "" and r.stdout == EXPECTED_MIXED)
        check("mixed stdout is sorted-key JSON with expected values", json.loads(r.stdout) == {"categories": {"alpha": 2, "beta": 1}, "file_count": {"max": 5, "min": 0, "sum": 8}, "has_self_test": {"false": 1, "true": 2}, "rows": 3})
        p = case("reordered", b"\n" + to_bytes(list(reversed(MIXED_ROWS))) + b"\n")
        r = run(p)
        check("row order and blank lines do not change stats", r.returncode == 0 and r.stdout == EXPECTED_MIXED)
        p = case("single", to_bytes([row("a")]))
        r = run(p)
        check("single row exits 0 with exact stats stdout", r.returncode == 0 and r.stderr == "" and r.stdout == EXPECTED_SINGLE)
        p = case("empty", b"\n\n")
        r = run(p)
        check("empty exits 1 silent with no stdout", r.returncode == 1 and r.stdout == "" and r.stderr == "")
        check("empty emits no null file_count stats", "null" not in r.stdout)
        def bad(name, data):
            p = case(name, data)
            r = run(p)
            check(name.replace("_", " ") + " exits 2 with no stdout", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
        bad("bad_json", b"not json\n")
        bad("non_object", b"[1,2]\n")
        r0 = row("a"); del r0["title"]
        bad("missing_field", to_bytes([r0]))
        r0 = row("a"); r0["surprise"] = 1
        bad("extra_field", to_bytes([r0]))
        r0 = row("a"); r0["has_self_test"] = 1
        bad("wrong_bool", to_bytes([r0]))
        r0 = row("a"); r0["file_count"] = "2"
        bad("wrong_file_count_type", to_bytes([r0]))
        r0 = row("a"); r0["file_count"] = True
        bad("bool_file_count", to_bytes([r0]))
        r0 = row("a"); r0["file_count"] = -1
        bad("negative_file_count", to_bytes([r0]))
        r0 = row("a"); r0["prompt"] = ""
        bad("empty_string", to_bytes([r0]))
        bad("duplicate_id", to_bytes([row("a"), row("a")]))
        bad("invalid_utf8", b"\xff\xfe\n")
        p = case("missing_input", None)
        r = run(p)
        check("missing input exits 2 with no stdout", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
    schema_path = os.path.join(HERE, "schema.json")
    ok_schema = False
    if os.path.isfile(schema_path):
        try:
            schema = json.loads(open(schema_path, encoding="utf-8").read())
            row_s = schema["$defs"]["row"]
            ok_schema = (set(schema.get("required", [])) == {"categories", "file_count", "has_self_test", "rows"}
                         and set(row_s.get("required", [])) == {"id", "title", "category", "has_self_test", "file_count", "prompt", "instruction"}
                         and row_s.get("additionalProperties") is False)
        except (ValueError, KeyError, TypeError):
            ok_schema = False
    check("schema.json matches stats and row shape", ok_schema)
    help_text = subprocess.run([sys.executable, CLI, "--help"], capture_output=True, text=True).stdout
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    flags = set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", readme))
    check("README mentions flags", flags == {"--input"})
    check("every README flag is in --help", all(f in help_text for f in flags))
    check("README says untested", "untested" in readme.lower())
    check("README documents exit 1 and exit 2", "- 1 valid-but-empty" in readme and "- 2 malformed" in readme)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
