#!/usr/bin/env python3
"""Self-test for make_dataset. No args, no network.
Run alone in this folder: python3 self_test.py
Offline path checks: header line, row count, required fields,
manifest sha256 matches the JSONL file, rerun byte-identical.
"""
import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_dataset as tool

FAILS = []
FIXTURE_PATH = os.path.join(HERE, "fixture", "fixture_api.json")


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run_offline(out_dir, date_str):
    rc = tool.main(["--offline", "--output-dir", out_dir,
                    "--date", date_str])
    check("offline CLI exits 0", rc == 0)
    jsonl = os.path.join(out_dir, "hf-trending-%s.jsonl" % date_str)
    manifest_path = os.path.join(out_dir,
                                 "hf-trending-%s.manifest.json" % date_str)
    check("jsonl file exists", os.path.isfile(jsonl))
    check("manifest file exists", os.path.isfile(manifest_path))
    return jsonl, manifest_path


def main():
    with open(FIXTURE_PATH, encoding="utf-8") as fh:
        fixture = json.load(fh)
    check("fixture is a non-empty list", isinstance(fixture, list) and len(fixture) > 0)
    check("fixture has 3 rows", len(fixture) == 3)
    raw_rows = tool.normalize_rows(fixture)
    check("extra field dropped", "extra_field_should_be_dropped" not in raw_rows[0])
    check("field order exact", list(raw_rows[0].keys()) == tool.FIELDS)
    try:
        tool.normalize_row({"downloads": 1})
        check("row missing id rejected", False)
    except ValueError:
        check("row missing id rejected", True)
    check("API URL exact", tool.API_URL ==
          "https://huggingface.co/api/datasets?sort=trendingScore&direction=-1")
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = os.path.join(tmp, "datasets")
        jsonl, manifest_path = run_offline(out_dir, "2026-01-02")
        with open(jsonl, "rb") as fh:
            data1 = fh.read()
        with open(manifest_path, encoding="utf-8") as fh:
            manifest1 = json.load(fh)
        lines = data1.decode("utf-8").splitlines()
        header = json.loads(lines[0])
        check("header type", header.get("type") == "header")
        check("header source is exact request URL", header.get("source") == tool.API_URL)
        check("header fields exact", header.get("fields") == tool.FIELDS)
        check("header row_count", header.get("row_count") == len(fixture))
        check("line count = header + rows", len(lines) == 1 + len(fixture))
        rows = [json.loads(line) for line in lines[1:]]
        check("row count matches fixture", len(rows) == len(fixture))
        for i, row in enumerate(rows):
            check("row %d required fields" % i,
                  list(row.keys()) == tool.FIELDS and all(k in row for k in tool.FIELDS))
            check("row %d id present" % i, bool(row["id"]))
            check("row %d tags is list" % i, isinstance(row["tags"], list))
        check("row 0 id from fixture", rows[0]["id"] == "fixture-org/example-alpha")
        check("manifest request_url exact", manifest1["request_url"] == tool.API_URL)
        check("manifest fetched_at present", bool(manifest1.get("fetched_at")))
        check("manifest row_count", manifest1["row_count"] == len(fixture))
        check("manifest file basename", manifest1["file"] == os.path.basename(jsonl))
        check("manifest sha256 matches file",
              manifest1["sha256"] == hashlib.sha256(data1).hexdigest())
        # Rerun into the same dir: bytes and manifest must be identical.
        jsonl2, manifest_path2 = run_offline(out_dir, "2026-01-02")
        with open(jsonl2, "rb") as fh:
            data2 = fh.read()
        with open(manifest_path2, encoding="utf-8") as fh:
            manifest2 = json.load(fh)
        check("rerun jsonl byte-identical", data2 == data1)
        check("rerun manifest identical", manifest2 == manifest1)
        check("rerun sha256 identical", manifest2["sha256"] == manifest1["sha256"])
        # --limit path
        rc = tool.main(["--offline", "--output-dir", out_dir,
                        "--date", "2026-01-03", "--limit", "1"])
        check("limit CLI exits 0", rc == 0)
        with open(os.path.join(out_dir, "hf-trending-2026-01-03.manifest.json"),
                  encoding="utf-8") as fh:
            limited = json.load(fh)
        check("limit row_count 1", limited["row_count"] == 1)
        # Missing fixture exits 2, no network attempted.
        rc = tool.main(["--offline", "--fixture",
                        os.path.join(tmp, "missing.json"),
                        "--output-dir", out_dir])
        check("missing fixture exits 2", rc == 2)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
