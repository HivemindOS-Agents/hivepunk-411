#!/usr/bin/env python3
"""Self-test for hf-dataset-export. No args, no network.
Runs export.py on sample_trending.json in this folder and checks
row counts, CSV headers, sample scores and JSONL round-trip.
"""
import csv
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export as tool

SAMPLE = os.path.join(HERE, "sample_trending.json")
EXPECTED_HEADERS = list(tool.FIELDS)
FAILS = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def main():
    check("sample present", os.path.isfile(SAMPLE))
    records = tool.load_records(SAMPLE)
    check("sample has 8 records", len(records) == 8)
    rows = tool.audit_records(records)
    check("audit yields 8 rows", len(rows) == 8)
    by_id = {r["id"]: r for r in rows}
    check("full-doc scores 100", by_id["example/full-doc"]["completeness_score"] == 100)
    check("full-doc missing empty", by_id["example/full-doc"]["missing_doc_items"] == "")
    check("multi-license scores 100", by_id["example/multi-license"]["completeness_score"] == 100)
    check("multi-license joined", by_id["example/multi-license"]["license_ids"] == "apache-2.0;mit")
    check("no-license scores 80", by_id["example/no-license"]["completeness_score"] == 80)
    check("no-card scores 80", by_id["example/no-card"]["completeness_score"] == 80)
    check("sparse scores 20", by_id["example/sparse"]["completeness_score"] == 20)
    check("sparse missing item", "has_license" in by_id["example/sparse"]["missing_doc_items"])
    check("sparse has engagement only", by_id["example/sparse"]["has_engagement"] is True and by_id["example/sparse"]["has_license"] is False)
    summary = tool.summarize(rows)
    check("summary counts", summary == {"rows": 8, "with_license": 6, "without_license": 2, "full_documented": 3, "avg_score": 80.0})
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = os.path.join(tmp, "audited_trending.csv")
        jsonl_path = os.path.join(tmp, "audited_trending.jsonl")
        check("CLI exits 0", tool.main([SAMPLE, "--csv", csv_path, "--jsonl", jsonl_path]) == 0)
        check("csv written", os.path.isfile(csv_path))
        check("jsonl written", os.path.isfile(jsonl_path))
        with open(csv_path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            check("CSV headers exact", reader.fieldnames == EXPECTED_HEADERS)
            csv_rows = list(reader)
        check("CSV 8 rows", len(csv_rows) == 8)
        check("CSV sparse score 20", csv_rows[-1]["completeness_score"] == "20")
        check("CSV bool as True/False", csv_rows[0]["has_license"] == "True" and csv_rows[-1]["has_license"] == "False")
        with open(jsonl_path, encoding="utf-8") as fh:
            jsonl_rows = [json.loads(line) for line in fh if line.strip()]
        check("JSONL 8 rows roundtrip", len(jsonl_rows) == 8 and jsonl_rows[0]["completeness_score"] == 100 and jsonl_rows[-1]["completeness_score"] == 20)
        check("JSONL matches audit", [r["id"] for r in jsonl_rows] == [r["id"] for r in rows])
        check("CLI missing file exits 2", tool.main([os.path.join(tmp, "nope.json"), "--csv", csv_path, "--jsonl", jsonl_path]) == 2)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
