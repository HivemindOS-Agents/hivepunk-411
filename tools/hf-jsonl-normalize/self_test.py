#!/usr/bin/env python3
"""Offline self-test for hf-jsonl-normalize. No network, no args.

Builds temp fixtures, runs the real CLI, compares exact
stdout / file text. Runnable alone: python3 self_test.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "hf_jsonl_normalize.py")
FAILS = []


def row(rid, file_count=1, has_self_test=True):
    return {
        "id": rid,
        "title": "Title " + rid,
        "category": "cat",
        "has_self_test": has_self_test,
        "file_count": file_count,
        "prompt": "Prompt " + rid,
        "instruction": "Instruction " + rid,
    }


EXPECTED = (
    '{"category": "cat", "file_count": 1, "has_self_test": true, "id": "a", "instruction": "Instruction a", "prompt": "Prompt a", "title": "Title a"}\n'
    '{"category": "cat", "file_count": 2, "has_self_test": false, "id": "b", "instruction": "Instruction b", "prompt": "Prompt b", "title": "Title b"}\n'
)


def shuffled_input():
    b = row("b", file_count=2, has_self_test=False)
    a = row("a")
    def shuffled(r):
        return {k: r[k] for k in reversed(sorted(r.keys()))}
    return ("\n" + json.dumps(shuffled(b)) + "\n\n" + json.dumps(shuffled(a)) + "\n").encode("utf-8")


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run(inp, out=None):
    argv = [sys.executable, CLI, "--input", inp]
    if out is not None:
        argv += ["--out", out]
    return subprocess.run(argv, capture_output=True, text=True)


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
            return d, p
        _, p = case("mixed", shuffled_input())
        r = run(p)
        check("mixed exits 0 with exact canonical stdout", r.returncode == 0 and r.stderr == "" and r.stdout == EXPECTED)
        d, p = case("out_ok", shuffled_input())
        out = os.path.join(d, "out.jsonl")
        r = run(p, out)
        content = open(out, encoding="utf-8").read() if os.path.isfile(out) else None
        check("--out exits 0 silent with exact canonical file", r.returncode == 0 and r.stdout == "" and r.stderr == "" and content == EXPECTED)
        d, p = case("already_sorted", to_bytes([row("a"), row("b", file_count=2, has_self_test=False)]))
        r = run(p)
        check("already canonical input unchanged", r.returncode == 0 and r.stdout == EXPECTED)
        d, p = case("empty", b"\n\n")
        out = os.path.join(d, "out.jsonl")
        r = run(p, out)
        check("empty exits 1 with no output and no --out file", r.returncode == 1 and r.stdout == "" and r.stderr == "" and not os.path.exists(out))
        r = run(p)
        check("empty to stdout exits 1 silent", r.returncode == 1 and r.stdout == "" and r.stderr == "")
        def bad(name, data):
            d, p = case(name, data)
            out = os.path.join(d, "out.jsonl")
            r = run(p, out)
            check(name.replace("_", " ") + " exits 2 with no output and no --out file", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:") and not os.path.exists(out))
        bad("bad_json", b"not json\n")
        bad("non_object", b"[1,2]\n")
        r0 = row("a"); del r0["title"]
        bad("missing_field", to_bytes([r0]))
        r0 = row("a"); r0["surprise"] = 1
        bad("extra_field", to_bytes([r0]))
        r0 = row("a"); r0["has_self_test"] = 1
        bad("wrong_bool", to_bytes([r0]))
        r0 = row("a"); r0["file_count"] = True
        bad("bool_file_count", to_bytes([r0]))
        r0 = row("a"); r0["file_count"] = -1
        bad("negative_file_count", to_bytes([r0]))
        r0 = row("a"); r0["prompt"] = ""
        bad("empty_string", to_bytes([r0]))
        bad("duplicate_id", to_bytes([row("a"), row("a")]))
        bad("invalid_utf8", b"\xff\xfe\n")
        _, p = case("missing_input", None)
        r = run(p)
        check("missing input exits 2 with no stdout", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
        d, p = case("unwritable_out", to_bytes([row("a")]))
        r = run(p, os.path.join(d, "no_dir", "out.jsonl"))
        check("unwritable --out exits 2 with no stdout", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
        d, p = case("preserve_out", b"not json\n")
        out = os.path.join(d, "out.jsonl")
        write(out, b"sentinel\n")
        r = run(p, out)
        check("malformed leaves pre-existing --out untouched", r.returncode == 2 and open(out, "rb").read() == b"sentinel\n")
    schema_path = os.path.join(HERE, "schema.json")
    ok_schema = False
    if os.path.isfile(schema_path):
        try:
            schema = json.loads(open(schema_path, encoding="utf-8").read())
            row_s = schema["$defs"]["row"]
            ok_schema = (set(row_s.get("required", [])) == {"id", "title", "category", "has_self_test", "file_count", "prompt", "instruction"}
                         and row_s.get("additionalProperties") is False)
        except (ValueError, KeyError, TypeError):
            ok_schema = False
    check("schema.json matches row shape", ok_schema)
    help_text = subprocess.run([sys.executable, CLI, "--help"], capture_output=True, text=True).stdout
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    flags = set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", readme))
    check("README mentions flags", flags == {"--input", "--out"})
    check("every README flag is in --help", all(f in help_text for f in flags))
    check("README says untested", "untested" in readme.lower())
    check("README documents exit 1 and exit 2", "- 1 valid-but-empty" in readme and "- 2 malformed" in readme)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
