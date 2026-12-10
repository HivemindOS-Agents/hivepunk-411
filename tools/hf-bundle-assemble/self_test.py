#!/usr/bin/env python3
"""Offline self-test for hf-bundle-assemble. No network, no args.

Builds temp fixtures, runs the real CLI, and compares assembled
bundles byte-for-byte. Runnable alone: python3 self_test.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "hf_bundle_assemble.py")
FAILS = []

ROWS = [
    {"id": "catA/task1", "title": "Alpha Task", "category": "catA", "has_self_test": True, "file_count": 3, "prompt": "Describe task catA/task1: Alpha Task [category: catA; has_self_test: true; file_count: 3]", "instruction": "Describe task catA/task1: Alpha Task [category: catA; has_self_test: true; file_count: 3]"},
    {"id": "catB/task2", "title": "Beta", "category": "catB", "has_self_test": False, "file_count": 1, "prompt": "Describe task catB/task2: Beta [category: catB; has_self_test: false; file_count: 1]", "instruction": "Describe task catB/task2: Beta [category: catB; has_self_test: false; file_count: 1]"},
]
DATA_BYTES = ("".join(json.dumps(r, sort_keys=True) + "\n" for r in ROWS) + "\n").encode("utf-8")
CARD_BYTES = b"---\nlicense: apache-2.0\n---\n\n# HivemindOS Agent Task Inventory\n\nRows: 2\n\ntrailing note\n"


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run(args):
    return subprocess.run([sys.executable, CLI] + args, capture_output=True, text=True)


def write(path, data):
    mode = "wb" if isinstance(data, bytes) else "w"
    with open(path, mode, newline=None if isinstance(data, bytes) else "\n") as fh:
        fh.write(data)


def readb(path):
    with open(path, "rb") as fh:
        return fh.read()


def assemble(tmp, name, data=DATA_BYTES, card=CARD_BYTES, input_name="in.jsonl", card_name="card.md", pre=None):
    src = os.path.join(tmp, name + "_src")
    os.makedirs(src)
    inp = os.path.join(src, input_name) if data is not None else os.path.join(src, "absent.jsonl")
    crd = os.path.join(src, card_name) if card is not None else os.path.join(src, "absent.md")
    if data is not None:
        write(inp, data)
    if card is not None:
        write(crd, card)
    target = os.path.join(tmp, name + "_bundle")
    if pre == "empty":
        os.makedirs(target)
    elif pre == "nonempty":
        os.makedirs(target)
        write(os.path.join(target, "keep.txt"), "keep\n")
    elif pre == "file":
        write(target, "x")
    r = run(["--input", inp, "--card", crd, "--target", target])
    return r, target, inp, crd


def no_bundle(target):
    return not os.path.exists(target)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        r, target, inp, crd = assemble(tmp, "good")
        check("valid assemble exits 0 silent", r.returncode == 0 and r.stdout == "" and r.stderr == "")
        check("bundle has exactly data.jsonl and README.md", sorted(os.listdir(target)) == ["README.md", "data.jsonl"])
        check("data.jsonl copied byte-for-byte", readb(os.path.join(target, "data.jsonl")) == DATA_BYTES)
        check("README.md copied byte-for-byte", readb(os.path.join(target, "README.md")) == CARD_BYTES)
        check("inputs unchanged", readb(inp) == DATA_BYTES and readb(crd) == CARD_BYTES)
        r, target, _, _ = assemble(tmp, "preempty", pre="empty")
        check("pre-existing empty target exits 0 with exact copy", r.returncode == 0 and readb(os.path.join(target, "data.jsonl")) == DATA_BYTES and readb(os.path.join(target, "README.md")) == CARD_BYTES)
        crlf_data = (DATA_BYTES.decode("utf-8").replace("\n", "\r\n") + "\r\n").encode("utf-8")
        crlf_card = CARD_BYTES.replace(b"\n", b"\r\n")
        r, target, _, _ = assemble(tmp, "crlf", data=crlf_data, card=crlf_card)
        check("CRLF fixture copied byte-for-byte", r.returncode == 0 and readb(os.path.join(target, "data.jsonl")) == crlf_data and readb(os.path.join(target, "README.md")) == crlf_card)
        r, target, _, _ = assemble(tmp, "empty", data=b"\n", card=CARD_BYTES.replace(b"Rows: 2", b"Rows: 0"))
        check("valid empty exits 1 creating nothing", r.returncode == 1 and r.stdout == "" and no_bundle(target))
        def bad(name, **kw):
            r, t, _, _ = assemble(tmp, name, **kw)
            check(name.replace("_", " ") + " exits 2 creating nothing", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:") and no_bundle(t))
        bad("rows_mismatch", card=CARD_BYTES.replace(b"Rows: 2", b"Rows: 3"))
        bad("missing_rows", card=b"# Card\n")
        bad("duplicated_rows", card=CARD_BYTES + b"Rows: 2\n")
        bad("bad_json", data=b"not json\n")
        row = dict(ROWS[0]); del row["title"]
        bad("missing_field", data=(json.dumps(row) + "\n").encode("utf-8"))
        row = dict(ROWS[0]); row["surprise"] = 1
        bad("extra_field", data=(json.dumps(row) + "\n").encode("utf-8"))
        row = dict(ROWS[0]); row["has_self_test"] = 1
        bad("wrong_bool", data=(json.dumps(row) + "\n").encode("utf-8"))
        row = dict(ROWS[0]); row["file_count"] = "3"
        bad("wrong_int", data=(json.dumps(row) + "\n").encode("utf-8"))
        row = dict(ROWS[0]); row["prompt"] = ""
        bad("empty_string", data=(json.dumps(row) + "\n").encode("utf-8"))
        dup = DATA_BYTES + DATA_BYTES.splitlines(keepends=True)[0]
        bad("duplicate_id", data=dup, card=CARD_BYTES.replace(b"Rows: 2", b"Rows: 3"))
        bad("missing_input", data=None)
        bad("missing_card", card=None)
        bad("invalid_utf8", data=b"\xff\xfe\n")
        r, target, _, _ = assemble(tmp, "nonempty_target", pre="nonempty")
        check("non-empty target exits 2 leaving its file untouched", r.returncode == 2 and readb(os.path.join(target, "keep.txt")) == b"keep\n")
        r, target, _, _ = assemble(tmp, "file_target", pre="file")
        check("target that is a file exits 2 leaving it untouched", r.returncode == 2 and readb(target) == b"x")
        src = os.path.join(tmp, "deep_src"); os.makedirs(src)
        inp = os.path.join(src, "in.jsonl"); crd = os.path.join(src, "card.md")
        write(inp, DATA_BYTES); write(crd, CARD_BYTES)
        deep = os.path.join(tmp, "no_parent", "bundle")
        r = run(["--input", inp, "--card", crd, "--target", deep])
        check("missing target parent exits 2 creating nothing", r.returncode == 2 and not os.path.exists(os.path.join(tmp, "no_parent")))
        inside_target = os.path.join(tmp, "inside_bundle")
        os.makedirs(inside_target)
        inside_inp = os.path.join(inside_target, "data.jsonl")
        write(inside_inp, DATA_BYTES)
        r = run(["--input", inside_inp, "--card", crd, "--target", inside_target])
        check("input inside target exits 2 leaving input untouched", r.returncode == 2 and readb(inside_inp) == DATA_BYTES and sorted(os.listdir(inside_target)) == ["data.jsonl"])
    schema_path = os.path.join(HERE, "schema.json")
    ok_schema = False
    if os.path.isfile(schema_path):
        try:
            schema = json.loads(open(schema_path, encoding="utf-8").read())
            row = schema["$defs"]["row"]
            ok_schema = (set(schema.get("required", [])) == {"data.jsonl", "README.md"}
                         and set(schema.get("properties", {}).keys()) == {"data.jsonl", "README.md"}
                         and schema.get("additionalProperties") is False
                         and set(row.get("required", [])) == {"id", "title", "category", "has_self_test", "file_count", "prompt", "instruction"}
                         and row.get("additionalProperties") is False)
        except (ValueError, KeyError, TypeError):
            ok_schema = False
    check("schema.json matches bundle and row shape", ok_schema)
    help_text = run(["--help"]).stdout
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    flags = set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", readme))
    check("README mentions flags", len(flags) >= 3)
    check("every README flag is in --help", all(f in help_text for f in flags))
    check("README says untested", "untested" in readme.lower())
    check("README documents exit 1 and exit 2", "Exit codes" in readme and "- 1 empty-valid" in readme and "- 2 malformed" in readme)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
