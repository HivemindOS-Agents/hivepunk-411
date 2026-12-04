#!/usr/bin/env python3
"""Self-test for hf-trending-audit. No args, no network (offline sample)."""
import csv, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import audit as tool
SAMPLE = os.path.join(HERE, "sample_trending.json")
FAILS = []
def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok: FAILS.append(name)
def main():
    check("sample present", os.path.isfile(SAMPLE))
    records = tool.load_snapshot(SAMPLE)
    check("8 sample records", len(records) == 8)
    rows = tool.audit(records); by_id = {r["id"]: r for r in rows}
    check("8 rows sorted desc by score", len(rows) == 8 and rows[0]["completeness_score"] >= rows[-1]["completeness_score"])
    check("full-doc score 100", by_id["example/full-doc"]["completeness_score"] == 100 and by_id["example/full-doc"]["has_license"] and by_id["example/full-doc"]["license_documented_in_card"])
    check("no-license flagged", not by_id["example/no-license"]["has_license"] and "license" in by_id["example/no-license"]["missing_doc_items"])
    check("sparse score 0", by_id["example/sparse"]["completeness_score"] == 0)
    check("top-level license not in card", by_id["example/license-no-card"]["has_license"] and not by_id["example/license-no-card"]["license_documented_in_card"] and by_id["example/license-no-card"]["license_ids"] == "apache-2.0")
    check("multi-license joined", by_id["example/multi-license"]["license_ids"] == "cc-by-4.0;mit")
    check("zero-signal missing item", "downloads_or_likes_signal" in by_id["example/zero-signal"]["missing_doc_items"])
    s = tool.summarise(rows)
    check("summary counts", s["total"] == 8 and s["with_license"] == 7 and s["without_license"] == 1 and s["fully_documented"] == 1)
    with tempfile.TemporaryDirectory() as tmp:
        jp, cp = os.path.join(tmp, "r.jsonl"), os.path.join(tmp, "r.csv")
        check("CLI exits 0", tool.main([SAMPLE, "--jsonl", jp, "--csv", cp]) == 0)
        lines = open(jp, encoding="utf-8").read().splitlines()
        check("JSONL 8 rows roundtrip", len(lines) == 8 and [json.loads(x)["id"] for x in lines] == [r["id"] for r in rows])
        with open(cp, newline="", encoding="utf-8") as fh:
            rd = list(csv.DictReader(fh))
        check("CSV 8 rows, bool as True/False", len(rd) == 8 and rd[0]["has_license"] in ("True", "False"))
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0
if __name__ == "__main__":
    sys.exit(main())
