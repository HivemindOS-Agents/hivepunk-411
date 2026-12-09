#!/usr/bin/env python3
"""Offline self-test for markdown-link-check. No network, no args.

Builds temp fixture trees, runs the real CLI, and compares
output exactly against EXPECTED below. Also checks schema.json
and error cases (exit 2 with no output file written).
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "check_links.py")
FAILS = []

EXPECTED = (
    '{"line": 2, "resolved": "b.md", "source": "a.md", "status": "ok", "target": "b.md"}\n'
    '{"line": 2, "resolved": "nope.md", "source": "a.md", "status": "missing", "target": "nope.md"}\n'
    '{"line": 3, "resolved": "b.md", "source": "a.md", "status": "ok", "target": "b.md#sec"}\n'
    '{"line": 3, "resolved": "b.md", "source": "a.md", "status": "ok", "target": "b.md"}\n'
    '{"line": 3, "resolved": "sub", "source": "a.md", "status": "ok", "target": "sub/"}\n'
    '{"line": 1, "resolved": "a.md", "source": "sub/c.md", "status": "ok", "target": "../a.md"}\n'
    '{"line": 1, "resolved": "gone.md", "source": "sub/c.md", "status": "missing", "target": "../gone.md#x"}\n'
    '{"line": 2, "resolved": "sub/pic.png", "source": "sub/c.md", "status": "missing", "target": "pic.png"}\n'
)

CLEAN_EXPECTED = (
    '{"line": 1, "resolved": "b.md", "source": "a.md", "status": "ok", "target": "b.md"}\n'
)


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run(*a):
    return subprocess.run([sys.executable, CLI, *a], capture_output=True, text=True)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def schema_ok(rows):
    path = os.path.join(HERE, "schema.json")
    if not os.path.isfile(path):
        return False
    try:
        schema = json.loads(read(path))
    except ValueError:
        return False
    required = {"source", "line", "target", "resolved", "status"}
    if set(schema.get("required", [])) != required:
        return False
    if set(schema.get("properties", {}).keys()) != required:
        return False
    if schema.get("additionalProperties") is not False:
        return False
    props = schema["properties"]
    for r in rows:
        if set(r.keys()) != required:
            return False
        if not isinstance(r["source"], str) or len(r["source"]) < props["source"].get("minLength", 0):
            return False
        if not isinstance(r["line"], int) or isinstance(r["line"], bool) or r["line"] < props["line"].get("minimum", 0):
            return False
        if not isinstance(r["target"], str):
            return False
        if not isinstance(r["resolved"], str) or len(r["resolved"]) < props["resolved"].get("minLength", 0):
            return False
        if r["status"] not in props["status"]["enum"]:
            return False
    return True


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, "docs")
        write(os.path.join(root, "a.md"),
              "# A\n"
              "[B](b.md) and [missing](nope.md)\n"
              '[web](https://example.com/x) [anchor](#top) [frag](b.md#sec) [titled](b.md "T") [dir](sub/) [mail](mailto:a@example.com)\n')
        write(os.path.join(root, "b.md"), "# B\n")
        write(os.path.join(root, "sub", "c.md"),
              "[up](../a.md) [gone](../gone.md#x)\n"
              "![pic](pic.png)\n")
        out = os.path.join(tmp, "report.jsonl")
        r = run("--root", root, "--out", out)
        check("missing targets exit 1", r.returncode == 1)
        got = read(out) if os.path.isfile(out) else ""
        check("output bytes equal expected exactly", got == EXPECTED)
        rows = [json.loads(x) for x in got.splitlines()] if got else []
        check("missing rows are nope.md, gone.md, sub/pic.png",
              [x["resolved"] for x in rows if x["status"] == "missing"] == ["nope.md", "gone.md", "sub/pic.png"])
        check("stdout mode equals file mode and exits 1", run("--root", root).stdout == EXPECTED and run("--root", root).returncode == 1)
        out2 = os.path.join(tmp, "report2.jsonl")
        run("--root", root, "--out", out2)
        check("deterministic across runs", os.path.isfile(out2) and read(out2) == got)
        check("schema.json present and rows satisfy it", bool(rows) and schema_ok(rows))
        # clean tree exits 0
        clean = os.path.join(tmp, "clean")
        write(os.path.join(clean, "a.md"), "[B](b.md) [web](https://example.com)\n")
        write(os.path.join(clean, "b.md"), "# B\n")
        rc = run("--root", clean)
        check("clean tree exits 0 with exact output", rc.returncode == 0 and rc.stdout == CLEAN_EXPECTED)
        # empty tree: no markdown, empty output, exit 0
        empty = os.path.join(tmp, "empty")
        os.makedirs(empty)
        re_ = run("--root", empty)
        check("empty tree exits 0 with empty output", re_.returncode == 0 and re_.stdout == "")
        # error cases: exit 2 and no output file
        no_out = os.path.join(tmp, "should_not_exist.jsonl")
        rbad = run("--root", os.path.join(tmp, "nope"), "--out", no_out)
        check("nonexistent root exits 2 with stderr error", rbad.returncode == 2 and rbad.stderr.startswith("error:"))
        check("no output file on bad root", not os.path.exists(no_out))
        a_file = os.path.join(root, "a.md")
        check("root that is a file exits 2", run("--root", a_file, "--out", no_out).returncode == 2 and not os.path.exists(no_out))
        check("missing --root exits 2", run().returncode == 2)
        check("missing --root with --out writes nothing", run("--out", no_out).returncode == 2 and not os.path.exists(no_out))
        bad_out = os.path.join(tmp, "is_a_dir")
        os.mkdir(bad_out)
        check("unwritable --out exits 2", run("--root", clean, "--out", bad_out).returncode == 2)
    help_text = run("--help").stdout
    readme = read(os.path.join(HERE, "README.md"))
    flags = set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", readme))
    check("README mentions flags", len(flags) >= 2)
    check("every README flag is in --help", all(f in help_text for f in flags))
    check("README says untested", "untested" in readme.lower())
    check("README documents exit 2", "Exit 2" in readme)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
