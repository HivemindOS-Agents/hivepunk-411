# SUBMISSION - hive-receipt-validator

Documentation only: it posts nothing, uploads nothing, and holds no keys
or credentials. The fields and flags below are the ones this folder's
scripts really use. Where an earlier version of this file described
`--out-dir` or `--validate`, those names were wrong and have been removed.

## Real output fields of make_submission.py

- name - string, default `hive-receipt-validator`
- version - semver X.Y.Z, default `0.1.0`
- receipts - non-empty list of objects with exactly `id` and `sha256`,
  sorted by `id` in the output
- receipts_sha256 - SHA-256 of the canonical JSON of that sorted list
  (sorted keys, compact separators, UTF-8)

No other fields are written. Run the scripts from this folder:

~~~bash
python3 make_submission.py receipts.json --out submission.json --name hive-receipt-validator --version 0.1.0
python3 validate.py submission.json
~~~

`validate.py` reads either a bare receipts list (as in
`sample_receipts.json`) or a submission object, and exits 0 only when the
object is valid, 1 when it is not, 2 when the file or JSON is unreadable.

## Untested / not confirmed

- The real Harness Leaderboard field names, endpoint, and any signature
  were never checked against the live service. Treat output as a draft.
- `receipts_sha256` is a local canonicalisation convention, not a
  confirmed upstream requirement.
- Submitting or posting anywhere is the owner's step, not this tool's.
- The `submission.json` committed in this folder is still a placeholder;
  regenerate it with the command above before relying on it.
