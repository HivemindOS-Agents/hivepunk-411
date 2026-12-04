# hive-receipt-validator

opportunity: opp-411-35
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/29

Stdlib-only validator for hive token receipts. The JSON Schema for a receipt is embedded in validate.py; the CLI checks required fields and types and exits 0/1/2. No network; receipt JSON is data, never executed.

## Files

- validate.py - embedded RECEIPT_SCHEMA, a small generic validator for the schema subset used (type, required, properties, additionalProperties, enum, pattern, minimum/maximum, exclusiveMinimum, minLength/maxLength, items), and the CLI. Booleans are not accepted as numbers/integers.
- sample_receipts.json - 6 sample receipts: 2 valid (one with optional fields), 4 invalid (missing tx_hash, zero amount, lowercase token_symbol, unknown status). Hashes/addresses are placeholders.
- self_test.py - imports validate.py, checks schema facts, valid/invalid fixtures, and CLI exit codes via temp files.
- README.md - this file, including the artifacts/test-command log below.

## Schema summary

Object, additionalProperties false. Required: receipt_id (string 1-128), token_symbol (string, ^[A-Z][A-Z0-9]{1,9}$), token_name (string 1-128), amount (number > 0), decimals (integer 0-18), chain (string 1-64), tx_hash (string, ^0x[0-9a-fA-F]{64}$), from_address (string 1-128), to_address (string 1-128), timestamp (integer > 0), status (enum confirmed/pending/failed). Optional: network_fee (number >= 0), fee_token (string 1-32), memo (string <= 512), tags (array of strings).

## Usage

~~~bash
cd tools/hive-receipt-validator
python3 validate.py sample_receipts.json
python3 validate.py path/to/receipt.json
python3 self_test.py
~~~

Input may be one receipt object or an object with a receipts list. Exit 0 all valid, 1 any invalid (errors printed), 2 unreadable file, bad JSON, or wrong top-level shape. Default input is sample_receipts.json beside the tool.

## Artifacts / test command log

Exact test command: `cd tools/hive-receipt-validator && python3 self_test.py`

This step could not run that command in its build environment, so no pass is claimed here. Complete output is written by the host runner to SELFTEST_OUTPUT.md in this folder; copy it from there. (Artifacts log is kept in this README because only four files can be committed in one step: validate.py, sample_receipts.json, self_test.py, README.md.)

## What is untested

Not run in the build environment for this step. Real Hive chain receipts were not checked: field names, address formats, tx_hash shape, token symbols and timestamp units are assumptions for this tool, on-chain confirmation is not performed, and the sample hashes/addresses are placeholders.
