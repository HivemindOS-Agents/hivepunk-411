#!/usr/bin/env python3
"""Self-test for audited-dataset-manifest. No args, no network.
Imports manifest.py, verifies manifest fields and SHA-256 hashes
against copied audited_trending.csv fixture and CLI output.
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import manifest as tool

FIXTURE = os.path.join(HERE, "audited_trending.csv")
EXPECTED_COLUMNS = ["id", "has_license", "license_ids", "license_documented_in_card", "has_card", "has_description", "has_language_or_task_tags", "has_engagement", "completeness_score", "missing_doc_items"]
FAILS = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    check("fixture present", os.path.isfile(FIXTURE))
    manifest = tool.build_manifest(FIXTURE)
    check("dataset name", manifest["dataset_name"] == "audited-trending-sample")
    check("source csv", manifest["source_csv"] == "audited_trending.csv")
    check("row count 8", manifest["row_count"] == 8)
    check("columns exact", manifest["columns"] == EXPECTED_COLUMNS)
    check("6 with license", manifest["with_license"] == 6)
    check("2 without license", manifest["without_license"] == 2)
    check("license rate 75.0", manifest["license_rate"] == 75.0)
    check("average score 80.0", manifest["average_score"] == 80.0)
    check("summary rows match", manifest["summary"]["rows"] == 8 and manifest["summary"]["license_rate"] == 75.0 and manifest["summary"]["average_score"] == 80.0)
    by_name = {f["name"]: f for f in manifest["files"]}
    check("file list has csv", "audited_trending.csv" in by_name)
    check("file list has manifest.py", "manifest.py" in by_name)
    check("csv hash correct", by_name.get("audited_trending.csv", {}).get("sha256") == sha256(FIXTURE))
    check("csv size correct", by_name.get("audited_trending.csv", {}).get("size") == os.path.getsize(FIXTURE))
    check("manifest.json excluded from file list", "manifest.json" not in by_name)
    check("all hashes are 64 hex", all(len(f["sha256"]) == 64 and all(c in "0123456789abcdef" for c in f["sha256"]) for f in manifest["files"]))
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(FIXTURE, os.path.join(tmp, "audited_trending.csv"))
        with open(os.path.join(tmp, "summary.json"), "w", encoding="utf-8") as fh:
            json.dump({"rows": 8, "license_rate": 75.0, "average_score": 80.0}, fh)
        out = os.path.join(tmp, "manifest.json")
        check("CLI exits 0", tool.main([os.path.join(tmp, "audited_trending.csv"), "--output", out]) == 0)
        check("manifest written", os.path.isfile(out))
        data = json.load(open(out, encoding="utf-8"))
        check("written row count", data["row_count"] == 8)
        check("written license rate", data["license_rate"] == 75.0)
        check("written average", data["average_score"] == 80.0)
        check("written summary source json", data["summary_source"] == "summary.json")
        wby = {f["name"]: f for f in data["files"]}
        check("written csv hash", wby["audited_trending.csv"]["sha256"] == sha256(os.path.join(tmp, "audited_trending.csv")))
        check("written summary hash", wby["summary.json"]["sha256"] == sha256(os.path.join(tmp, "summary.json")))
        check("CLI missing file exits 2", tool.main([os.path.join(tmp, "nope.csv"), "--output", out]) == 2)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
