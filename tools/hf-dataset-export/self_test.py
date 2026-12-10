#!/usr/bin/env python3
"""Offline self-test for hf-dataset-bundle-check. No network, no args.

Builds temp bundle fixtures, runs the real CLI, and compares
the manifest byte-for-byte with an exactly constructed expected
manifest. Runnable alone: python3 self_test.py
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "hf_dataset_bundle_check.py")
FAILS = []

ROWS = [
    {"id": "catA/task1", "title": "Alpha Task", "category": "catA", "has_self_test": True, "file_count": 3, "prompt": "Describe task catA/task1: Alpha Task [category: catA; has_self_test: true; file_count: 3]", "instruction": "Describe task catA/task1: Alpha Task [category: catA; has_self_test: true; file_count: 3]"},
    {"id": "catB/task2", "title": "Beta", "category": "catB", "has_self_test": False, "file_count": 1, "prompt": "Describe task catB/task2: Beta [category: catB; has_self_test: false; file_count: 1]", "instruction": "Describe task catB/task2: Beta [category: catB; has_self_test: false; file_count: 1]"},
]
DATA_TEXT = "".join(json.dumps(r, sort_keys=True) + "\n" for r in ROWS)
CARD_TEXT = "---\nlicense: apache-2.0\n---\n\n# HivemindOS Agent Task Inventory\n\nRows: 2\n"
EXTRA_TEXT = "extra note\n"


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run(args):
    return subprocess.run([sys.executable, CLI] + args, capture_output=True, text=True)


def write(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(data)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def entry(bundle, rel):
    data = open(os.path.join(bundle, rel), "rb").read()
    return {"path": rel, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}


def manifest_text(bundle, rows, exclude=()):
    files = []
    for dirpath, dirnames, filenames in os.walk(bundle):
        for name in filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, bundle).replace(os.sep, "/")
            if rel in exclude:
                continue
            files.append(entry(bundle, rel))
    files.sort(key=lambda e: e["path"])
    return json.dumps({"files": files, "rows": rows}, sort_keys=True, indent=2) + "\n"


def make_bundle(tmp, name, data=DATA_TEXT, card=CARD_TEXT, extra=True, second_data=False):
    bundle = os.path.join(tmp, name)
    os.makedirs(bundle)
    if data is not None:
        write(os.path.join(bundle, "data.jsonl"), data)
    if second_data:
        write(os.path.join(bundle, "more.jsonl"), DATA_TEXT)
    if card is not None:
        write(os.path.join(bundle, "README.md"), card)
    if extra:
        os.makedirs(os.path.join(bundle, "sub"))
        write(os.path.join(bundle, "sub", "note.txt"), EXTRA_TEXT)
    return bundle


def bad_case(tmp, name, bundle):
    out = os.path.join(tmp, name + ".manifest.json")
    r = run(["--bundle", bundle, "--out", out])
    return (r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:") and not os.path.exists(out))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        bundle = make_bundle(tmp, "good")
        expected = manifest_text(bundle, 2)
        r = run(["--bundle", bundle])
        check("valid bundle exits 0", r.returncode == 0)
        check("stdout manifest equals exact expected manifest", r.stdout == expected)
        out = os.path.join(tmp, "manifest.json")
        r2 = run(["--bundle", bundle, "--out", out])
        check("--out exits 0 with empty stdout", r2.returncode == 0 and r2.stdout == "")
        check("--out file equals exact expected manifest", os.path.isfile(out) and read(out) == expected)
        inner = os.path.join(bundle, "manifest.json")
        r3 = run(["--bundle", bundle, "--out", inner])
        check("in-bundle --out exits 0 and is excluded from manifest", r3.returncode == 0 and read(inner) == expected)
        empty = make_bundle(tmp, "empty", data="\n", card=CARD_TEXT.replace("Rows: 2", "Rows: 0"), extra=False)
        empty_out = os.path.join(tmp, "empty_manifest.json")
        r4 = run(["--bundle", empty, "--out", empty_out])
        check("valid empty bundle exits 1 writing nothing", r4.returncode == 1 and r4.stdout == "" and not os.path.exists(empty_out))
        check("Rows mismatch exits 2 writing nothing", bad_case(tmp, "mismatch", make_bundle(tmp, "mismatch", card=CARD_TEXT.replace("Rows: 2", "Rows: 3"))))
        check("missing Rows line exits 2 writing nothing", bad_case(tmp, "norows", make_bundle(tmp, "norows", card="# Card\n")))
        check("duplicated Rows line exits 2 writing nothing", bad_case(tmp, "duprows", make_bundle(tmp, "duprows", card=CARD_TEXT + "Rows: 2\n")))
        check("missing README.md exits 2 writing nothing", bad_case(tmp, "nocard", make_bundle(tmp, "nocard", card=None)))
        check("no data file exits 2 writing nothing", bad_case(tmp, "nodata", make_bundle(tmp, "nodata", data=None)))
        check("two data files exits 2 writing nothing", bad_case(tmp, "twodata", make_bundle(tmp, "twodata", second_data=True)))
        check("malformed JSON exits 2 writing nothing", bad_case(tmp, "badjson", make_bundle(tmp, "badjson", data="not json\n")))
        row = dict(ROWS[0]); del row["title"]
        check("missing field exits 2 writing nothing", bad_case(tmp, "missing", make_bundle(tmp, "missing", data=json.dumps(row) + "\n")))
        row = dict(ROWS[0]); row["surprise"] = 1
        check("extra field exits 2 writing nothing", bad_case(tmp, "extra", make_bundle(tmp, "extra", data=json.dumps(row) + "\n")))
        row = dict(ROWS[0]); row["has_self_test"] = 1
        check("wrong boolean exits 2 writing nothing", bad_case(tmp, "wrongbool", make_bundle(tmp, "wrongbool", data=json.dumps(row) + "\n")))
        row = dict(ROWS[0]); row["file_count"] = "3"
        check("wrong integer exits 2 writing nothing", bad_case(tmp, "wrongint", make_bundle(tmp, "wrongint", data=json.dumps(row) + "\n")))
        row = dict(ROWS[0]); row["prompt"] = ""
        check("empty string exits 2 writing nothing", bad_case(tmp, "emptystr", make_bundle(tmp, "emptystr", data=json.dumps(row) + "\n")))
        check("duplicate id exits 2 writing nothing", bad_case(tmp, "dup", make_bundle(tmp, "dup", data=DATA_TEXT + DATA_TEXT.splitlines()[0] + "\n", card=CARD_TEXT.replace("Rows: 2", "Rows: 3"))))
        r5 = run(["--bundle", os.path.join(tmp, "absent"), "--out", os.path.join(tmp, "x.json")])
        check("missing bundle exits 2 writing nothing", r5.returncode == 2 and r5.stdout == "" and not os.path.exists(os.path.join(tmp, "x.json")))
        afile = os.path.join(tmp, "afile")
        write(afile, "x")
        check("bundle that is a file exits 2", run(["--bundle", afile]).returncode == 2)
        bad_out = os.path.join(tmp, "is_a_dir")
        os.mkdir(bad_out)
        check("unwritable --out exits 2", run(["--bundle", bundle, "--out", bad_out]).returncode == 2)
    schema_path = os.path.join(HERE, "schema.json")
    ok_schema = False
    if os.path.isfile(schema_path):
        try:
            schema = json.loads(read(schema_path))
            item = schema["properties"]["files"]["items"]
            ok_schema = (set(schema.get("required", [])) == {"files", "rows"}
                         and set(schema.get("properties", {}).keys()) == {"files", "rows"}
                         and schema.get("additionalProperties") is False
                         and set(item.get("required", [])) == {"path", "sha256", "size"}
                         and set(item.get("properties", {}).keys()) == {"path", "sha256", "size"}
                         and item.get("additionalProperties") is False)
        except (ValueError, KeyError, TypeError):
            ok_schema = False
    check("schema.json matches manifest shape", ok_schema)
    help_text = run(["--help"]).stdout
    readme = read(os.path.join(HERE, "README.md"))
    flags = set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", readme))
    check("README mentions flags", len(flags) >= 2)
    check("every README flag is in --help", all(f in help_text for f in flags))
    check("README says untested", "untested" in readme.lower())
    check("README documents exit 1 and exit 2", "Exit codes" in readme and "- 1 empty-valid" in readme and "- 2 malformed" in readme)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
