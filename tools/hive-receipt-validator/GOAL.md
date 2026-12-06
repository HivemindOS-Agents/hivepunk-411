# GOAL — hive-receipt-validator

## Checkable goal
Ship a working, locally runnable offline receipt validator and
submission helper in `tools/hive-receipt-validator/`.

Files in this folder, reconciled with each other:

- `validate.py` — Python stdlib only, no network. Validates a
  receipts list `[{id, sha256}, ...]` (e.g. `sample_receipts.json`)
  or a submission object (see below) including its
  `receipts_sha256` hash check. Exit 0 = all valid, 1 = any
  invalid, 2 = unreadable/bad JSON/usage. Input files are data,
  never executed.
- `receipt_schema.json` — JSON Schema (draft 2020-12) for the
  submission object written by `make_submission.py`. It requires
  exactly `name`, `version`, `receipts`, `receipts_sha256`;
  `receipts` is a non-empty array of objects with exactly `id`
  (non-empty string) and `sha256` (64 lowercase hex chars);
  `version` is `X.Y.Z`; `receipts_sha256` is 64 lowercase hex.
- `sample_receipts.json` — exactly two receipts, `receipt-1` and
  `receipt-2`, each with exactly `id` and `sha256` (64 lowercase
  hex chars), with unique ids. It is the `receipts` array shape
  used inside a submission object.
- `make_submission.py` — stdlib only, no network. Writes a
  submission JSON with exactly the fields `name`, `version`,
  `receipts`, `receipts_sha256` (no aliases, no `url`, no
  `entry_command`): `name` is a non-empty string, `version` is
  `X.Y.Z`, `receipts` is a non-empty list of `{id, sha256}`
  objects with unique ids and 64-char lowercase hex hashes, and
  `receipts_sha256` is the SHA-256 of the canonical receipts
  JSON (sorted keys, compact separators).
- `self_test.py` — standalone offline test (see below).

Superseded descriptions: any earlier field set for this tool
such as a Hive-token receipt (receipt_id, tx_hash,
from_account, to_account, asset, timestamp, status, chain/memo)
or a submission with `url`/`entry_command` does not match
`validate.py`, `receipt_schema.json`, `sample_receipts.json` or
`make_submission.py` as they now exist, and must not be used.

## Done criteria (all checkable)
- [ ] `python3 validate.py sample_receipts.json` exits 0 and prints
      `valid: 2 receipt(s) passed` (sample has 2 receipts).
- [ ] `python3 self_test.py` exits 0 standalone with `SELF-TEST PASSED`
      in host-logged `SELFTEST_OUTPUT.md` in the tool folder.
- [ ] `make_submission.py` output JSON has exactly the keys
      `name, version, receipts, receipts_sha256` (no aliases),
      proven by the self-test's exact-key checks, and
      `submission.json` in this folder is that output, regenerated
      via the exact command in ARTIFACTS.md.
- [ ] `receipt_schema.json` required/properties match the real
      fields `name, version, receipts, receipts_sha256` and the
      receipt keys `id, sha256`, proven by the self-test.
- [ ] No network use at runtime; every file the tool reads is data,
      never executed; nothing is posted or uploaded by the tool.

## Tasks
1. [x] DONE — Build validate.py CLI (exit 0/1/2), receipt_schema.json,
       sample_receipts.json with only validating receipts, README,
       standalone self_test.py covering make_submission.py,
       validate.py, the schema, the sample, and the README-vs-CLI
       self-check.
2. [x] DONE — Reconcile SUBMISSION.md and this GOAL.md to the real
       fields `name, version, receipts, receipts_sha256`; record
       the real host self-test output (SELF-TEST PASSED) in
       ARTIFACTS.md.
3. [x] DONE — This step: update this GOAL.md to name validate.py,
       receipt_schema.json and sample_receipts.json with the real
       fields, refresh submission.json to the regenerated shape,
       and record the exact self-test command and real output in
       ARTIFACTS.md, marked PASSED only because the output shows
       SELF-TEST PASSED.
4. [ ] NEXT — Owner regenerates `submission.json` with the exact
       command in ARTIFACTS.md (its `receipts_sha256` must be the
       tool-computed hash; this authoring step could not recompute
       that hash, so the committed copy must be replaced by the
       regenerated file before it is relied on), then confirms
       `python3 validate.py submission.json` exits 0.
5. [ ] NEXT — Re-check any live leaderboard discussion fields
       before any submission; submitting/posting is the owner's
       step, not the tool's. The tool's real submission fields are
       `name, version, receipts, receipts_sha256`, which may differ
       from what a live page asks for. No live check was made here.
