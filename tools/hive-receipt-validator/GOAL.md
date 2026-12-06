# GOAL — hivepunk-411

## Checkable goal
Ship a working, locally runnable Hive token receipt validator and a
leaderboard submission helper in `tools/hive-receipt-validator/`.

Note on scope, reconciled with `make_submission.py`'s real output:
the submission helper's output fields are `name`, `version`,
`receipts`, `receipts_sha256` (see item 4 below). Any other field
set previously described for the submission output ( name, url,
entry_command, version ) does not match the tool and is superseded.
Fields outside that reconciliation — e.g. whether `validate.py`,
`receipt_schema.json` or `sample_receipts.json` exist — were not
changed by the field-reconciliation step and remain as previously
written; treat them as unconfirmed where they conflict with the
files actually present in this folder.

1. `receipt_schema.json` defines a Hive token receipt (receipt_id,
   tx_hash, from_account, to_account, asset {amount, symbol},
   timestamp, status, optional chain/memo).
2. `validate.py` (Python stdlib only, no network) validates a single
   receipt object or a list against that schema: exit 0 = all valid,
   1 = any invalid, 2 = unreadable/bad JSON/bad schema/usage.
3. `sample_receipts.json` contains only receipts that validate.
4. `make_submission.py` (stdlib only, no network) writes a submission
   JSON with exactly the fields `name`, `version`, `receipts`,
   `receipts_sha256` (in that set, no aliases): `name` is a non-empty
   string, `version` is `X.Y.Z`, `receipts` is a non-empty list of
   `{id, sha256}` objects with unique ids and 64-char lowercase hex
   hashes, and `receipts_sha256` is the SHA-256 of the canonical
   receipts JSON.
5. `self_test.py` passes standalone in the tool folder:
   `cd tools/hive-receipt-validator && python3 self_test.py`
   (no arguments, no network), and `llms.txt` at the repo root links
   `tools/hive-receipt-validator/`.

## Done criteria (all checkable)
- [ ] `validate.py sample_receipts.json` exits 0 and prints
      `valid: 3 receipt(s) passed` (host-run, logged).
- [ ] `self_test.py` exits 0 standalone with `SELF-TEST PASSED` in
      host-logged `SELFTEST_OUTPUT.md` in the tool folder.
- [ ] `make_submission.py` output JSON has exactly the keys
      `name, version, receipts, receipts_sha256` (no aliases),
      proven by the self-test's exact-key checks.
- [ ] `llms.txt` at the repo root links `tools/hive-receipt-validator/`.
- [ ] No network use at runtime; every file the tool reads is data,
      never executed; nothing is posted or uploaded by the tool.

## Tasks
1. [x] DONE — Build receipt schema, stdlib validate.py CLI (exit
       0/1/2), sample_receipts.json, README, standalone self_test.py.
2. [x] DONE — Fix sample_receipts.json so every entry validates;
       host self-test passed (SELF-TEST PASSED, logged).
3. [ ] NOW — This step: write this GOAL.md, link
       `tools/hive-receipt-validator/` from root `llms.txt`, and
       keep standalone `self_test.py` passing (no pass claimed
       without logged host output).
4. [ ] NEXT — Owner places GOAL.md and llms.txt at the repo root
       (this tool commit can only write inside the tool folder),
       then confirms the new host self-test run is logged as passed.
5. [ ] NEXT — Re-check the live leaderboard discussion fields
       before any submission; submitting/posting is the owner's
       step, not the tool's. Note the tool's real submission fields
       are `name, version, receipts, receipts_sha256`, which may
       differ from what the live page asks for.
