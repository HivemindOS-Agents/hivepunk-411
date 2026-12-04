#!/usr/bin/env python3
"""Self-test for hive-receipt-validator. No args, no network.
Imports validate.py, checks valid/invalid receipts and CLI
exit codes 0/1/2 using temp files, plus the committed schema
and sample_receipts.json when present in this folder.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import validate as tool

SCHEMA_PATH = os.path.join(HERE, "receipt_schema.json")
SAMPLE_PATH = os.path.join(HERE, "sample_receipts.json")
FAILS = []

VALID = {
    "receipt_id": "hive-valid-001",
    "tx_hash": "a" * 40,
    "from_account": "alice.test",
    "to_account": "bob-test",
    "asset": {"amount": "12.500", "symbol": "HIVE"},
    "timestamp": "2026-12-04T10:00:00Z",
    "status": "confirmed",
    "chain": "hive",
    "memo": "self-test",
}


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def main():
    check("schema present", os.path.isfile(SCHEMA_PATH))
    schema = tool.load_json(SCHEMA_PATH)
    check("schema title", schema.get("title") == "HiveTokenReceipt")
    check("schema required fields", set(schema.get("required", [])) == {"receipt_id", "tx_hash", "from_account", "to_account", "asset", "timestamp", "status"})
    check("valid receipt passes", tool.validate(VALID, schema) == [])
    missing = dict(VALID); del missing["tx_hash"]
    check("missing tx_hash fails", any("tx_hash" in e for e in tool.validate(missing, schema)))
    bad_pattern = dict(VALID); bad_pattern["receipt_id"] = "nope"
    check("bad receipt_id pattern fails", bool(tool.validate(bad_pattern, schema)))
    bad_enum = dict(VALID); bad_enum["status"] = "done"
    check("bad status enum fails", bool(tool.validate(bad_enum, schema)))
    bad_amount = dict(VALID); bad_amount["asset"] = {"amount": "1.2.3", "symbol": "HIVE"}
    check("bad amount fails", bool(tool.validate(bad_amount, schema)))
    bad_time = dict(VALID); bad_time["timestamp"] = "not-a-date"
    check("bad timestamp fails", bool(tool.validate(bad_time, schema)))
    extra = dict(VALID); extra["surprise"] = 1
    check("additional property fails", bool(tool.validate(extra, schema)))
    check("bool is not integer", tool.validate(True, {"type": "integer"}) != [])
    if os.path.isfile(SAMPLE_PATH):
        sample = tool.load_json(SAMPLE_PATH)
        results = tool.validate_receipts(sample, schema)
        check("sample file has receipts", len(results) >= 1)
        check("sample file all valid", all(not errs for _, errs in results))
        for i, errs in results:
            if errs:
                print("sample[%d] errors: %s" % (i, errs))
    else:
        print("skip sample_receipts.json not present in this folder")
    with tempfile.TemporaryDirectory() as tmp:
        good = os.path.join(tmp, "good.json")
        bad = os.path.join(tmp, "bad.json")
        broken = os.path.join(tmp, "broken.json")
        json.dump([VALID], open(good, "w", encoding="utf-8"))
        json.dump([missing], open(bad, "w", encoding="utf-8"))
        open(broken, "w", encoding="utf-8").write("{not json")
        check("CLI valid exits 0", tool.main([good, "--schema", SCHEMA_PATH]) == 0)
        check("CLI invalid exits 1", tool.main([bad, "--schema", SCHEMA_PATH]) == 1)
        check("CLI missing file exits 2", tool.main([os.path.join(tmp, "nope.json"), "--schema", SCHEMA_PATH]) == 2)
        check("CLI bad JSON exits 2", tool.main([broken, "--schema", SCHEMA_PATH]) == 2)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
