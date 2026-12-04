#!/usr/bin/env python3
"""Self-test for harness-submission-fixtures. No args, no network.
Imports and runs the tool's own export.py on the fixtures.json sample
copied into this folder, then compares JSONL/CSV output (counts,
headers, schema, field values) with what should be in fixtures.json.
"""
import csv, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export as tool  # the tool under test

FIXTURES = os.path.join(HERE, "fixtures.json")
REQUIRED_ROW = ("id", "source_format", "name", "repo_url", "run_command", "license", "expected_missing", "expected_valid", "notes")
FAILS = []

def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)

def main():
    check("fixtures.json sample present", os.path.isfile(FIXTURES))
    data = tool.load_records(FIXTURES)
    records = data["records"]
    check("record_count matches", data.get("record_count") == len(records) == 10)
    check("export schema constant", tuple(tool.RECORD_FIELDS) == REQUIRED_ROW)
    expected_rows = [tool.record_to_row(r) for r in records]
    check("record_to_row preserves ids/order", [r["id"] for r in expected_rows] == [r["id"] for r in records])
    check("record_to_row flattens submission", expected_rows[3]["name"] == "Domyn-Agents" and "headless" in expected_rows[3]["run_command"])
    with tempfile.TemporaryDirectory() as tmp:
        jsonl_path = os.path.join(tmp, "out.jsonl")
        csv_path = os.path.join(tmp, "out.csv")
        # Run the tool's own export functions and its CLI entry point.
        result = tool.export(data, jsonl_path, csv_path)
        check("export returns jsonl rows", len(result.get("jsonl", [])) == len(records))
        check("export returns csv rows", len(result.get("csv", [])) == len(records))
        rc = tool.main([FIXTURES, "--jsonl", jsonl_path, "--csv", csv_path])
        check("export CLI exits 0", rc == 0)
        with open(jsonl_path, encoding="utf-8") as fh:
            lines = [ln for ln in fh.read().splitlines() if ln.strip()]
        check("JSONL line count == records", len(lines) == len(records))
        jsonl_rows = [json.loads(ln) for ln in lines]
        check("JSONL rows equal expected rows", jsonl_rows == expected_rows)
        check("JSONL schema keys", all(tuple(r.keys()) == REQUIRED_ROW for r in jsonl_rows))
        check("JSONL valid flags match fixtures", [r["expected_valid"] for r in jsonl_rows] == [r["expected_valid"] for r in records])
        check("JSONL domyn missing-license", jsonl_rows[5]["id"] == "domyn-agents-missing-license" and jsonl_rows[5]["expected_missing"] == ["license"] and jsonl_rows[5]["license"] is None)
        with open(csv_path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            check("CSV header == schema", tuple(reader.fieldnames or ()) == REQUIRED_ROW)
            csv_rows = list(reader)
        check("CSV row count == records", len(csv_rows) == len(records))
        check("CSV ids match JSONL", [r["id"] for r in csv_rows] == [r["id"] for r in jsonl_rows])
        check("CSV domyn headless row", csv_rows[3]["name"] == "Domyn-Agents" and csv_rows[3]["expected_valid"] == "true" and "headless" in csv_rows[3]["run_command"])
        check("CSV missing encoded", csv_rows[5]["expected_missing"] == "license" and csv_rows[5]["expected_valid"] == "false")
        check("CSV all-missing row", csv_rows[7]["expected_missing"] == "name;repo_url;run_command;license")
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0

if __name__ == "__main__":
    sys.exit(main())
