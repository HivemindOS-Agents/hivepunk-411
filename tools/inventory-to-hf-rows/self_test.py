#!/usr/bin/env python3
"""Offline self-test for inventory-to-hf-rows. No network, no args.

Builds temp fixtures, runs the real CLI, compares output
exactly. Runnable alone: python3 self_test.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "inventory_to_hf_rows.py")
FAILS = []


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


def prompt_for(r):
    return "Describe task %s: %s [category: %s; has_self_test: %s; file_count: %d]" % (
        r["id"], r["title"], r["category"],
        "true" if r["has_self_test"] else "false", r["file_count"])


def out_row(r):
    row = dict(r)
    row["prompt"] = prompt_for(r)
    row["instruction"] = prompt_for(r)
    return row


INPUT_ROWS = [
    {"id": "catA/task1", "title": "Alpha Task", "category": "catA", "has_self_test": True, "file_count": 3},
    {"id": "task3_top", "title": "Gamma", "category": "root", "has_self_test": False, "file_count": 0},
]
INPUT_TEXT = "\n".join(json.dumps(r) for r in INPUT_ROWS) + "\n\n"
EXPECTED_ROWS = [out_row(r) for r in sorted(INPUT_ROWS, key=lambda r: r["id"])]
EXPECTED = "".join(json.dumps(r, sort_keys=True) + "\n" for r in EXPECTED_ROWS)


def schema_ok(rows):
    path = os.path.join(HERE, "schema.json")
    if not os.path.isfile(path):
        return False
    try:
        schema = json.loads(read(path))
    except ValueError:
        return False
    required = {"id", "title", "category", "has_self_test", "file_count", "prompt", "instruction"}
    if set(schema.get("required", [])) != required:
        return False
    if set(schema.get("properties", {}).keys()) != required:
        return False
    if schema.get("additionalProperties") is not False:
        return False
    for r in rows:
        if set(r.keys()) != required:
            return False
        if not isinstance(r["id"], str) or not r["id"]:
            return False
        if not isinstance(r["title"], str) or not r["title"]:
            return False
        if not isinstance(r["category"], str) or not r["category"]:
            return False
        if not isinstance(r["has_self_test"], bool):
            return False
        if not isinstance(r["file_count"], int) or isinstance(r["file_count"], bool) or r["file_count"] < 0:
            return False
        if r["prompt"] != r["instruction"] or r["prompt"] != prompt_for(r):
            return False
    return True


def bad_case(tmp, name, text, use_file=True):
    out = os.path.join(tmp, name + ".out.jsonl")
    if use_file:
        src = os.path.join(tmp, name + ".jsonl")
        write(src, text)
        r = run(["--input", src, "--out", out])
    else:
        r = run(["--out", out], inp=text)
    return r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:") and not os.path.exists(out)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "inventory.jsonl")
        write(src, INPUT_TEXT)
        r = run(["--input", src])
        check("file input exits 0", r.returncode == 0)
        check("file input stdout equals exact expected JSONL", r.stdout == EXPECTED)
        rows = [json.loads(x) for x in r.stdout.splitlines()] if r.stdout else []
        check("schema.json present and rows satisfy it", bool(rows) and schema_ok(rows))
        check("rows sorted by id", [x["id"] for x in rows] == sorted(x["id"] for x in rows))
        r2 = run([], inp=INPUT_TEXT)
        check("stdin input exits 0 with exact expected JSONL", r2.returncode == 0 and r2.stdout == EXPECTED)
        out = os.path.join(tmp, "hf_rows.jsonl")
        r3 = run(["--input", src, "--out", out])
        check("--out exits 0 with empty stdout", r3.returncode == 0 and r3.stdout == "")
        check("--out file equals exact expected JSONL", os.path.isfile(out) and read(out) == EXPECTED)
        empty_src = os.path.join(tmp, "empty.jsonl")
        write(empty_src, "\n\n")
        re_ = run(["--input", empty_src])
        check("valid empty file input exits 1 with empty output", re_.returncode == 1 and re_.stdout == "")
        rs = run([], inp="")
        check("valid empty stdin exits 1 with empty output", rs.returncode == 1 and rs.stdout == "")
        empty_out = os.path.join(tmp, "empty_out.jsonl")
        ro = run(["--input", empty_src, "--out", empty_out])
        check("empty input with --out exits 1 and writes empty file", ro.returncode == 1 and os.path.isfile(empty_out) and read(empty_out) == "")
        check("malformed JSON exits 2 writing nothing", bad_case(tmp, "badjson", "not json\n"))
        check("non-object line exits 2 writing nothing", bad_case(tmp, "nonobj", "[1, 2]\n"))
        missing = dict(INPUT_ROWS[0]); del missing["title"]
        check("missing field exits 2 writing nothing", bad_case(tmp, "missing", json.dumps(missing) + "\n"))
        extra = dict(INPUT_ROWS[0]); extra["surprise"] = 1
        check("extra field exits 2 writing nothing", bad_case(tmp, "extra", json.dumps(extra) + "\n"))
        wrong = dict(INPUT_ROWS[0]); wrong["has_self_test"] = 1
        check("wrong bool type exits 2 writing nothing", bad_case(tmp, "wrongbool", json.dumps(wrong) + "\n"))
        wrong2 = dict(INPUT_ROWS[0]); wrong2["file_count"] = "3"
        check("wrong int type exits 2 writing nothing", bad_case(tmp, "wrongint", json.dumps(wrong2) + "\n"))
        wrong3 = dict(INPUT_ROWS[0]); wrong3["title"] = ""
        check("empty title exits 2 writing nothing", bad_case(tmp, "emptytitle", json.dumps(wrong3) + "\n"))
        dup = INPUT_TEXT + json.dumps(INPUT_ROWS[0]) + "\n"
        check("duplicate id exits 2 writing nothing", bad_case(tmp, "dup", dup))
        check("malformed stdin exits 2 writing nothing", bad_case(tmp, "badstdin", "{oops\n", use_file=False))
        no_out = os.path.join(tmp, "nope", "out.jsonl")
        check("missing input file exits 2 writing nothing", run(["--input", os.path.join(tmp, "absent.jsonl"), "--out", no_out]).returncode == 2 and not os.path.exists(no_out))
        bad_out = os.path.join(tmp, "is_a_dir")
        os.mkdir(bad_out)
        check("unwritable --out exits 2", run(["--input", src, "--out", bad_out]).returncode == 2)
    help_text = run(["--help"]).stdout
    readme = read(os.path.join(HERE, "README.md"))
    flags = set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", readme))
    check("README mentions flags", len(flags) >= 2)
    check("every README flag is in --help", all(f in help_text for f in flags))
    check("README says untested", "untested" in readme.lower())
    check("README documents exit 1 and exit 2", "Exit 1" in readme and "Exit 2" in readme)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
