#!/usr/bin/env python3
"""Offline self-test for receipt-to-dataset-pipeline. No network, no args.

Builds a 3-receipt fixture directory in a temp folder, runs the real CLI,
and compares with expected values computed here independently.
Also checks schema.json beside pipeline.py against the produced rows,
and expected_output.txt (README example, receipts_sha256 shortened)
against the produced rows.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PIPE = os.path.join(HERE, "pipeline.py")
FAILS = []

H_C = "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
H_A = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
H_B = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run(*a):
    return subprocess.run([sys.executable, PIPE, *a], capture_output=True, text=True)


def write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def make_fixture(d):
    # filename order (zeta, alpha, mid) differs from id order (a, b, c)
    write(os.path.join(d, "01-zeta.json"), json.dumps({"id": "receipt-c", "sha256": H_C}))
    write(os.path.join(d, "02-alpha.json"), json.dumps({"id": "receipt-a", "hash": "0x" + H_A.upper()}))
    write(os.path.join(d, "03-mid.json"), json.dumps({"id": "receipt-b", "sha256": "zz", "hash": H_B}))
    write(os.path.join(d, "notes.txt"), "not a receipt")
    write(os.path.join(d, "broken.json"), "{not json")


def expected(name, version):
    receipts = [{"id": "receipt-a", "sha256": H_A},
                {"id": "receipt-b", "sha256": H_B},
                {"id": "receipt-c", "sha256": H_C}]
    h = hashlib.sha256(json.dumps(receipts, sort_keys=True, separators=(",", ":"),
                                  ensure_ascii=False).encode("utf-8")).hexdigest()
    rows = [{"id": r["id"], "sha256": r["sha256"], "submission": name, "version": version,
             "receipts_sha256": h, "receipt_index": i, "receipt_count": 3}
            for i, r in enumerate(receipts)]
    text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    sub = {"name": name, "version": version, "receipts": receipts, "receipts_sha256": h}
    return rows, text, sub, h


def expected_output_ok(produced_text, produced_rows, h):
    # expected_output.txt matches the README runnable example (--name demo,
    # default version 0.1.0) with receipts_sha256 shortened to <64-hex>.
    # Substitute the independently computed h, then require exact equality.
    path = os.path.join(HERE, "expected_output.txt")
    if not os.path.isfile(path):
        return False
    template = read(path)
    if "<64-hex>" not in template:
        return False
    filled = template.replace("<64-hex>", h)
    if filled != produced_text:
        return False
    try:
        filled_rows = [json.loads(x) for x in filled.splitlines() if x.strip()]
    except ValueError:
        return False
    return filled_rows == produced_rows


def schema_ok(rows):
    path = os.path.join(HERE, "schema.json")
    if not os.path.isfile(path):
        return False
    try:
        schema = json.loads(read(path))
    except ValueError:
        return False
    keys = set(rows_exp_keys())
    if set(schema.get("required", [])) != keys:
        return False
    if set(schema.get("properties", {}).keys()) != keys:
        return False
    if schema.get("additionalProperties") is not False:
        return False
    props = schema["properties"]
    for r in rows:
        if set(r.keys()) != keys:
            return False
        for f in ("id", "sha256", "submission", "version", "receipts_sha256"):
            pat = props[f].get("pattern")
            if pat and not re.match(pat, r[f]):
                return False
            if isinstance(r[f], str) and len(r[f]) < props[f].get("minLength", 0):
                return False
        if not isinstance(r["receipt_index"], int) or isinstance(r["receipt_index"], bool):
            return False
        if r["receipt_index"] < props["receipt_index"].get("minimum", 0):
            return False
        if not isinstance(r["receipt_count"], int) or isinstance(r["receipt_count"], bool):
            return False
        if r["receipt_count"] < props["receipt_count"].get("minimum", 1):
            return False
    return True


def rows_exp_keys():
    return {"id", "sha256", "submission", "version", "receipts_sha256", "receipt_index", "receipt_count"}


def main():
    rows_exp, text_exp, sub_exp, h = expected("receipt-dir-ingest", "0.1.0")
    with tempfile.TemporaryDirectory() as tmp:
        fx = os.path.join(tmp, "fixtures")
        os.mkdir(fx)
        make_fixture(fx)
        out = os.path.join(tmp, "dataset.jsonl")
        subp = os.path.join(tmp, "submission.json")
        r = run("--from-dir", fx, "--out", out, "--submission", subp)
        check("CLI exits 0", r.returncode == 0)
        got = read(out) if os.path.isfile(out) else ""
        rows = [json.loads(x) for x in got.splitlines()] if got else []
        check("three rows", len(rows) == 3)
        check("row order is sorted id, not filename order",
              [x["id"] for x in rows] == ["receipt-a", "receipt-b", "receipt-c"])
        check("receipt hashes normalised (0x/uppercase/fallback)",
              [x["sha256"] for x in rows] == [H_A, H_B, H_C])
        check("receipts_sha256 equals independent hash on every row",
              all(x["receipts_sha256"] == h for x in rows))
        check("receipt_index and receipt_count",
              [(x["receipt_index"], x["receipt_count"]) for x in rows] == [(0, 3), (1, 3), (2, 3)])
        check("rows equal expected rows", rows == rows_exp)
        check("dataset.jsonl bytes equal expected text", got == text_exp)
        check("stdout mode equals file mode", run("--from-dir", fx).stdout == text_exp)
        out2 = os.path.join(tmp, "dataset2.jsonl")
        run("--from-dir", fx, "--out", out2)
        check("deterministic across runs", os.path.isfile(out2) and read(out2) == got)
        sub = json.loads(read(subp)) if os.path.isfile(subp) else {}
        check("--submission file equals expected submission", sub == sub_exp)
        check("submission has exactly four keys",
              set(sub) == {"name", "version", "receipts", "receipts_sha256"})
        r2 = run("--from-dir", fx, "--name", "demo", "--version", "1.2.3")
        check("--name/--version reach rows", r2.returncode == 0 and r2.stdout == expected("demo", "1.2.3")[1])
        # expected_output.txt: README example params are --name demo with
        # default version 0.1.0; that run's rows must match the file exactly
        # (placeholder <64-hex> replaced by the independently computed h).
        demo_rows, demo_text, _demo_sub, demo_h = expected("demo", "0.1.0")
        r_demo = run("--from-dir", fx, "--name", "demo")
        demo_produced = [json.loads(x) for x in r_demo.stdout.splitlines()] if r_demo.stdout else []
        check("expected_output.txt present and rows match it exactly",
              r_demo.returncode == 0 and demo_h == h and
              expected_output_ok(r_demo.stdout, demo_produced, h) and
              demo_produced == demo_rows and r_demo.stdout == demo_text)
        check("schema.json present and rows satisfy it", bool(rows) and schema_ok(rows))

        # error exits
        check("missing dir exits 2", run("--from-dir", os.path.join(tmp, "nope")).returncode == 2)
        empty = os.path.join(tmp, "empty")
        os.mkdir(empty)
        write(os.path.join(empty, "x.txt"), "x")
        check("no usable receipts exits 2", run("--from-dir", empty).returncode == 2)
        dup = os.path.join(tmp, "dup")
        os.mkdir(dup)
        write(os.path.join(dup, "a.json"), json.dumps({"id": "same", "sha256": H_A}))
        write(os.path.join(dup, "b.json"), json.dumps({"id": "same", "sha256": H_B}))
        rd = run("--from-dir", dup)
        check("duplicate id exits 2", rd.returncode == 2 and "duplicate" in rd.stderr)
        check("bad version exits 2", run("--from-dir", fx, "--version", "1.0").returncode == 2)
        check("missing --from-dir exits 2", run().returncode == 2)
        bad_out = os.path.join(tmp, "is_a_dir")
        os.mkdir(bad_out)
        check("unwritable --out exits 2", run("--from-dir", fx, "--out", bad_out).returncode == 2)
        check("no output file on error",
              not os.path.exists(os.path.join(tmp, "nope.jsonl")) and
              run("--from-dir", dup, "--out", os.path.join(tmp, "nope.jsonl")).returncode == 2 and
              not os.path.exists(os.path.join(tmp, "nope.jsonl")))

    # README flags must exist in the real CLI
    help_text = run("--help").stdout
    readme = read(os.path.join(HERE, "README.md"))
    flags = set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", readme))
    check("README mentions flags", len(flags) >= 4)
    check("every README flag is in --help", all(f in help_text for f in flags))
    check("README says untested", "untested" in readme.lower())
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
