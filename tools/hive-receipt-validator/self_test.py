#!/usr/bin/env python3
"""Offline self-test for make_submission.py. No args, no network."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_submission as tool

FAILS = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run_cli(*args):
    return subprocess.run([sys.executable, os.path.join(HERE, "make_submission.py"), *args], capture_output=True, text=True)


def main():
    obj = tool.build_submission("cli-agent", "0.1.0")
    check("build name/version", obj["name"] == "cli-agent" and obj["version"] == "0.1.0")
    check("build receipts hash", obj["receipts_sha256"] == tool.receipts_hash(obj["receipts"]))
    check("valid object passes", tool.validate_object(obj) == [])
    bad = dict(obj); bad["version"] = "1.0"
    check("bad version rejected", bool(tool.validate_object(bad)))
    bad2 = json.loads(json.dumps(obj)); bad2["receipts"][0]["sha256"] = "xyz"
    check("bad receipt sha rejected", bool(tool.validate_object(bad2)))
    bad3 = json.loads(json.dumps(obj)); bad3["extra"] = 1
    check("extra top key rejected", bool(tool.validate_object(bad3)))
    bad4 = json.loads(json.dumps(obj)); bad4["receipts"].append(dict(bad4["receipts"][0]))
    check("duplicate receipt id rejected", bool(tool.validate_object(bad4)))
    tampered = json.loads(json.dumps(obj)); tampered["receipts"][0]["sha256"] = hashlib.sha256(b"other").hexdigest()
    check("tampered receipt hash rejected", bool(tool.validate_object(tampered)))
    with tempfile.TemporaryDirectory() as tmp:
        r = run_cli("--name", "cli-agent", "--version", "0.1.0", "--out-dir", tmp)
        check("CLI exits 0", r.returncode == 0)
        path = os.path.join(tmp, "submission.json")
        check("CLI wrote submission.json", os.path.isfile(path))
        check("CLI output names submission", "submission.json" in r.stdout)
        first = open(path, "rb").read()
        r2 = run_cli("--name", "cli-agent", "--version", "0.1.0", "--out-dir", tmp)
        check("CLI regenerated exits 0", r2.returncode == 0)
        check("regenerated matches first", open(path, "rb").read() == first)
        v = run_cli("--validate", path)
        check("CLI --validate exits 0", v.returncode == 0)
        missing = run_cli("--name", "x", "--version", "0.1.0", "--out-dir", os.path.join(tmp, "nope"))
        check("CLI missing dir exits 2", missing.returncode == 2)
        badver = run_cli("--name", "x", "--version", "nope", "--out-dir", tmp)
        check("CLI bad version exits 2", badver.returncode == 2)
        badjson = os.path.join(tmp, "bad.json")
        open(badjson, "w").write("{not json")
        bj = run_cli("--validate", badjson)
        check("CLI bad JSON exits 2", bj.returncode == 2)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
