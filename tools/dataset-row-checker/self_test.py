#!/usr/bin/env python3
"""Offline self-test for dataset-row-checker. No network, no args.

Builds temp dataset.jsonl fixtures (good + tampered variants), runs the
real CLI, and checks exit codes. Expected hashes are computed here.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "checker.py")
FAILS = []

H_A = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
H_B = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
H_C = "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
RECEIPTS = [{"id": "receipt-a", "sha256": H_A}, {"id": "receipt-b", "sha256": H_B}, {"id": "receipt-c", "sha256": H_C}]


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run(*a):
    return subprocess.run([sys.executable, CLI, *a], capture_output=True, text=True)


def canonical(receipts):
    return hashlib.sha256(json.dumps(receipts, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def good_rows():
    h = canonical(RECEIPTS)
    return [{"id": r["id"], "sha256": r["sha256"], "submission": "demo", "version": "0.1.0",
             "receipts_sha256": h, "receipt_index": i, "receipt_count": 3} for i, r in enumerate(RECEIPTS)]


def write_rows(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")


def mutated(rows, changes_by_index=None):
    # changes_by_index: {row_index: {field: value}} passed positionally.
    # Previously this was **kwargs, so int indexes raised
    # TypeError: keywords must be strings. int(idx) also accepts
    # a string key such as "0" if one is ever passed.
    out = [dict(r) for r in rows]
    for idx, changes in (changes_by_index or {}).items():
        out[int(idx)].update(changes)
    return out


def main():
    rows = good_rows()
    with tempfile.TemporaryDirectory() as tmp:
        def case(name, data_rows, expect_ok, needle=None, raw=None):
            p = os.path.join(tmp, name.replace(" ", "_") + ".jsonl")
            if raw is not None:
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(raw)
            else:
                write_rows(p, data_rows)
            r = run("--input", p)
            ok = (r.returncode == 0) if expect_ok else (r.returncode == 2)
            if needle is not None:
                ok = ok and needle in (r.stderr + r.stdout)
            check(name + (" exits 0" if expect_ok else " exits 2"), ok)
            return r
        r = case("good file", rows, True)
        check("good file reports 3 rows", "3 rows" in r.stdout)
        check("good file --quiet exits 0 silent", run("--input", os.path.join(tmp, "good_file.jsonl"), "--quiet").stdout == "")
        # tampered: valid-hex but wrong receipt sha256 -> recomputed hash mismatch
        case("tampered receipt sha256", mutated(rows, {0: {"sha256": H_B}}), False, "receipts_sha256 does not match")
        # tampered: receipts_sha256 field itself, kept consistent across rows
        case("tampered receipts_sha256", [dict(r, receipts_sha256="0" * 64) for r in rows], False, "does not match")
        # unsorted rows (also breaks index order, but sorted-by-id is reported)
        case("unsorted rows", [rows[1], rows[0], rows[2]], False, "sorted by id")
        # index gap: 0,2,2 with count still 3
        case("index gap", mutated(rows, {1: {"receipt_index": 2}}), False, "contiguous")
        # inconsistent submission: one row different version
        case("inconsistent version", mutated(rows, {2: {"version": "0.2.0"}}), False, "inconsistent version")
        # inconsistent submission: one row different receipts_sha256
        case("inconsistent receipts_sha256", mutated(rows, {1: {"receipts_sha256": "f" * 64}}), False, "inconsistent receipts_sha256")
        # bad hex hash
        case("bad hex sha256", mutated(rows, {0: {"sha256": "zz"}}), False, "sha256 must be 64-hex")
        # extra key and missing key
        case("extra key", mutated(rows, {0: {"extra": 1}}), False, "exactly keys")
        bad = [dict(r) for r in rows]
        del bad[0]["version"]
        case("missing key", bad, False, "exactly keys")
        # wrong receipt_count vs row count
        case("wrong receipt_count", [dict(r, receipt_count=2) for r in rows], False, "does not match row count")
        case("not json line", None, False, "not valid JSON", raw="{oops\n")
        case("empty file", None, False, "empty", raw="")
        check("missing file exits 2", run("--input", os.path.join(tmp, "nope.jsonl")).returncode == 2)
        check("missing --input exits 2", run().returncode == 2)
    help_text = run("--help").stdout
    with open(os.path.join(HERE, "README.md"), encoding="utf-8") as fh:
        readme = fh.read()
    flags = set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", readme))
    check("README mentions flags", len(flags) >= 2)
    check("every README flag is in --help", all(f in help_text for f in flags))
    check("README says untested", "untested" in readme.lower())
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
