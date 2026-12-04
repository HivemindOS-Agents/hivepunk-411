# hive-receipt-validator

opportunity: opp-411-35

Stdlib-only, no-network validator for Hive token receipts. It validates local receipt JSON (a single object or a list) against receipt_schema.json, a JSON Schema for receipts with receipt_id, tx_hash, from_account, to_account, asset {amount, symbol}, timestamp, status, optional chain and memo. It implements the schema subset used here (required, type, enum, pattern, min/max length, date-time format, items, additionalProperties). Receipt and schema files are data, never executed; the tool never queries Hive or any network service.

## Files

- receipt_schema.json - JSON Schema (draft 2020-12) for a Hive token receipt.
- validate.py - CLI validator. Exit 0 all valid, 1 any invalid, 2 unreadable/bad JSON/bad schema/usage errors.
- sample_receipts.json - sample receipts used as the default CLI input (committed in this folder; not part of the 4-file host commit limit for the step that built this README, so it is left untouched there).
- self_test.py - standalone self-test: imports validate.py, checks valid/invalid receipts in memory and CLI exit codes 0/1/2 in a temp dir, and validates sample_receipts.json when present.
- README.md - this file.

Sample receipt shape:

~~~json
{
  "receipt_id": "hive-valid-001",
  "tx_hash": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "from_account": "alice.test",
  "to_account": "bob-test",
  "asset": {"amount": "12.500", "symbol": "HIVE"},
  "timestamp": "2026-12-04T10:00:00Z",
  "status": "confirmed",
  "chain": "hive",
  "memo": "self-test"
}
~~~

## Usage

~~~bash
cd tools/hive-receipt-validator
python3 validate.py sample_receipts.json
python3 validate.py sample_receipts.json --schema receipt_schema.json
python3 self_test.py
~~~

Defaults: input sample_receipts.json beside the tool, schema receipt_schema.json beside it. Each receipt prints valid/invalid lines, then a summary. Exit codes: 0 all valid, 1 any invalid, 2 unreadable/bad JSON/bad schema.

## Test command

Exact test command: `cd tools/hive-receipt-validator && python3 self_test.py`

This step could not run that command in its build environment, so no pass is claimed here. Complete output is written by the host runner to SELFTEST_OUTPUT.md in this folder; copy it from there.

## What is untested

Not run in the build environment for this step. Untested: live Hive chain data (by design, no network), full JSON Schema draft features beyond the subset listed above, receipts with chains/symbols outside the schema enums (they will correctly fail validation), and large receipt files beyond the small samples exercised by the self-test.
