#!/usr/bin/env python3
"""Offline self-test for hf-rows-diff. No network, no args.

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
CLI = os.path.join(HERE, "hf_rows_diff.py")
FAILS = []


def row(rid, title=None, file_count=1, has_self_test=True):
    return {
        "id": rid,
        "title": title or ("Title " + rid),
        "category": "cat",
        "has_self_test": has_self_test,
        "file_count": file_count,
        "prompt": "Prompt " + rid,
        "instruction": "Instruction " + rid,
    }


OLD = [row("a"), row("b", file_count=1), row("c")]
NEW = [row("a"), row("b", file_count=2), row("d")]
EXPECTED = (
    '{\n'
    '  "added": {\n'
    '    "count": 1,\n'
    '    "ids": [\n'
    '      "d"\n'
    '    ]\n'
    '  },\n'
    '  "changed": {\n'
    '    "count": 1,\n'
    '    "ids": [\n'
    '      "b"\n'
    '    ]\n'
    '  },\n'
    '  "removed": {\n'
    '    "count": 1,\n'
    '    "ids": [\n'
    '      "c"\n'
    '    ]\n'
    '  },\n'
    '  "unchanged": {\n'
    '    "count": 1,\n'
    '    "ids": [\n'
    '      "a"\n'
    '    ]\n'
    '  }\n'
    '}\n'
)


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run(old_path, new_path):
    return subprocess.run([sys.executable, CLI, "--old", old_path, "--new", new_path], capture_output=True, text=True)


def write(path, data):
    mode = "wb" if isinstance(data, bytes) else "w"
    with open(path, mode, newline=None if isinstance(data, bytes) else "\n") as fh:
        fh.write(data)


def to_bytes(rows):
    return ("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)).encode("utf-8")


def pair(tmp, name, old_data, new_data):
    d = os.path.join(tmp, name); os.makedirs(d)
    op = os.path.join(d, "old.jsonl"); np_ = os.path.join(d, "new.jsonl")
    if old_data is not None:
        write(op, old_data)
    if new_data is not None:
        write(np_, new_data)
    return op, np_


def main():
    with tempfile.TemporaryDirectory() as tmp:
        op, np_ = pair(tmp, "mixed", to_bytes(OLD), to_bytes(NEW))
        r = run(op, np_)
        check("mixed diff exits 0 with exact expected JSON", r.returncode == 0 and r.stderr == "" and r.stdout == EXPECTED)
        op, np_ = pair(tmp, "reorder", to_bytes(OLD), to_bytes(list(reversed(NEW))))
        r = run(op, np_)
        check("row order does not change diff", r.returncode == 0 and r.stdout == EXPECTED)
        op, np_ = pair(tmp, "identical", to_bytes(OLD), to_bytes(OLD))
        r = run(op, np_)
        got = json.loads(r.stdout) if r.stdout else {}
        check("identical files all unchanged", r.returncode == 0 and got.get("unchanged") == {"count": 3, "ids": ["a", "b", "c"]} and got.get("changed") == {"count": 0, "ids": []} and got.get("added") == {"count": 0, "ids": []} and got.get("removed") == {"count": 0, "ids": []})
        changed_title = [row("a"), row("b", title="Other", file_count=1), row("c")]
        op, np_ = pair(tmp, "changed_title", to_bytes(OLD), to_bytes(changed_title))
        r = run(op, np_)
        got = json.loads(r.stdout) if r.stdout else {}
        check("any field differing counts as changed", r.returncode == 0 and got.get("changed") == {"count": 1, "ids": ["b"]})
        op, np_ = pair(tmp, "both_empty", b"\n", b"")
        r = run(op, np_)
        check("both empty exits 1 with no output", r.returncode == 1 and r.stdout == "" and r.stderr == "")
        op, np_ = pair(tmp, "new_empty", to_bytes(OLD), b"\n")
        r = run(op, np_)
        got = json.loads(r.stdout) if r.stdout else {}
        check("new empty exits 0 all removed", r.returncode == 0 and got.get("removed") == {"count": 3, "ids": ["a", "b", "c"]} and got.get("added") == {"count": 0, "ids": []})
        op, np_ = pair(tmp, "old_empty", b"", to_bytes(NEW))
        r = run(op, np_)
        got = json.loads(r.stdout) if r.stdout else {}
        check("old empty exits 0 all added", r.returncode == 0 and got.get("added") == {"count": 3, "ids": ["a", "b", "d"]} and got.get("removed") == {"count": 0, "ids": []})
        def bad(name, old_data=None, new_data=None):
            op, np_ = pair(tmp, name, to_bytes(OLD) if old_data is None else old_data, to_bytes(NEW) if new_data is None else new_data)
            r = run(op, np_)
            check(name.replace("_", " ") + " exits 2 with no stdout", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
        bad("bad_json_new", new_data=b"not json\n")
        bad("bad_json_old", old_data=b"[1,2]\n")
        r0 = row("a"); del r0["title"]
        bad("missing_field", new_data=to_bytes([r0]))
        r0 = row("a"); r0["surprise"] = 1
        bad("extra_field_old", old_data=to_bytes([r0]))
        r0 = row("a"); r0["has_self_test"] = 1
        bad("wrong_bool", new_data=to_bytes([r0]))
        r0 = row("a"); r0["file_count"] = True
        bad("bool_file_count", new_data=to_bytes([r0]))
        r0 = row("a"); r0["prompt"] = ""
        bad("empty_string", old_data=to_bytes([r0]))
        bad("duplicate_id", new_data=to_bytes([row("a"), row("a")]))
        bad("invalid_utf8", new_data=b"\xff\xfe\n")
        op, np_ = pair(tmp, "missing_new", to_bytes(OLD), None)
        r = run(op, np_)
        check("missing new file exits 2 with no stdout", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
    schema_path = os.path.join(HERE, "schema.json")
    ok_schema = False
    if os.path.isfile(schema_path):
        try:
            schema = json.loads(open(schema_path, encoding="utf-8").read())
            entry = schema["$defs"]["entry"]
            row_s = schema["$defs"]["row"]
            ok_schema = (set(schema.get("required", [])) == {"added", "changed", "removed", "unchanged"}
                         and set(schema.get("properties", {}).keys()) == {"added", "changed", "removed", "unchanged"}
                         and schema.get("additionalProperties") is False
                         and set(entry.get("required", [])) == {"count", "ids"}
                         and set(row_s.get("required", [])) == {"id", "title", "category", "has_self_test", "file_count", "prompt", "instruction"})
        except (ValueError, KeyError, TypeError):
            ok_schema = False
    check("schema.json matches output and row shape", ok_schema)
    help_text = subprocess.run([sys.executable, CLI, "--help"], capture_output=True, text=True).stdout
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    flags = set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", readme))
    check("README mentions flags", flags == {"--old", "--new"})
    check("every README flag is in --help", all(f in help_text for f in flags))
    check("README says untested", "untested" in readme.lower())
    check("README documents exit 1 and exit 2", "- 1 both empty" in readme and "- 2 malformed" in readme)
    check("README defines changed as both-files only", "changed = ids present in both files" in readme)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
