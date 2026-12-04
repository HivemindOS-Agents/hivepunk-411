#!/usr/bin/env python3
"""Self-test for hive-receipt-validator. No args, no network.
Imports validate.py, checks the embedded schema, valid/invalid fixtures
from sample_receipts.json, and CLI exit codes (0/1/2).
"""
import copy
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import validate as tool

SAMPLE = os.path.join(HERE, "sample_receipts.json")
FAILS = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def main():
    check("schema is object type", tool.RECEIPT_SCHEMA.get("type") == "object")
    check("schema required fields", set(tool.RECEIPT_SCHEMA["required"]) == {"receipt_id", "token_symbol", "token_name", "amount", "decimals", "chain", "tx_hash", "from_address", "to_address", "timestamp", "status"})
    check("schema forbids extra fields", tool.RECEIPT_SCHEMA.get("additionalProperties") is False)
    with open(SAMPLE, encoding="utf-8") as handle:
        sample = json.load(handle)
    receipts = sample["receipts"]
    check("sample has 6 receipts", len(receipts) == 6)
    by_id = {item["receipt_id"]: item for item in receipts}
    check("fixture valid", tool.validate_receipt(by_id["valid-001"]) == [])
    check("fixture valid with optional", tool.validate_receipt(by_id["valid-002"]) == [])
    missing = copy.deepcopy(by_id["valid-001"])
    del missing["tx_hash"]
    check("missing tx_hash invalid", any("tx_hash" in error for error in tool.validate_receipt(missing)))
    bad_amount = copy.deepcopy(by_id["valid-001"])
    bad_amount["amount"] = 0
    check("zero amount invalid", any("amount" in error for error in tool.validate_receipt(bad_amount)))
    bad_symbol = copy.deepcopy(by_id["valid-001"])
    bad_symbol["token_symbol"] = "lower"
    check("lowercase symbol invalid", any("token_symbol" in error for error in tool.validate_receipt(bad_symbol)))
    bad_status = copy.deepcopy(by_id["valid-001"])
    bad_status["status"] = "unknown"
    check("bad status invalid", any("status" in error for error in tool.validate_receipt(bad_status)))
    extra = copy.deepcopy(by_id["valid-001"])
    extra["surprise"] = "x"
    check("extra field invalid", any("surprise" in error for error in tool.validate_receipt(extra)))
    bool_amount = copy.deepcopy(by_id["valid-001"])
    bool_amount["amount"] = True
    check("bool is not a number", tool.validate_receipt(bool_amount) != [])
    with tempfile.TemporaryDirectory() as tmp:
        good_path = os.path.join(tmp, "good.json")
        with open(good_path, "w", encoding="utf-8") as handle:
            json.dump(by_id["valid-001"], handle)
        check("CLI valid exits 0", tool.main([good_path]) == 0)
        bad_path = os.path.join(tmp, "bad.json")
        with open(bad_path, "w", encoding="utf-8") as handle:
            json.dump(missing, handle)
        check("CLI invalid exits 1", tool.main([bad_path]) == 1)
        check("CLI missing file exits 2", tool.main([os.path.join(tmp, "nope.json")]) == 2)
        junk_path = os.path.join(tmp, "junk.json")
        with open(junk_path, "w", encoding="utf-8") as handle:
            handle.write("not json")
        check("CLI bad JSON exits 2", tool.main([junk_path]) == 2)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
