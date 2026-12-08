# SUBMISSION — hive-receipt-validator

Documentation only: it posts nothing, uploads nothing, and includes no keys or credentials. Field names below were reconciled with `make_submission.py`'s real output; where this file previously described different fields, those descriptions were stale and have been removed.

## Real output fields of make_submission.py

`make_submission.py` writes `submission.json` with exactly these fields, no others:

- `name` — string, e.g. `hive-receipt-validator` (default; or `--name`)
- `version` — string in `X.Y.Z` form, e.g. `0.1.0` (default; or `--version`)
- `receipts` — non-empty list of objects, each with exactly `id` (non-empty string) and `sha256` (64 lowercase hex chars). The sample receipt built in has id `receipt-1`.
- `receipts_sha256` — SHA-256 of the canonical JSON of `receipts` (sorted keys, compact separators), as computed by `receipts_hash()` in `make_submission.py`.

Generate it with (exact commands in README.md):

~~~bash
cd tools/hive-receipt-validator
python3 make_submission.py --name hive-receipt-validator --version 0.1.0 --out-dir /tmp/out
python3 make_submission.py --validate /tmp/out/submission.json
~~~

If `name`, `version`, `receipts` or `receipts_sha256` changes, regenerate `submission.json` and update any copy-paste text to match it exactly.

## What is untested / could not be confirmed

- A leaderboard or forum layout built around any other field set (for example name/url/entry_command/version) does not match this tool's real output fields and must not be used as-is. The live discussion page was not fetched here, so its current required fields could not be confirmed; re-check the live page before any submission, and adapt the post to its actual fields.
- Posting itself is untested by design: no comment was posted, no account was used, and no submission status is claimed.
- `self_test.py` does not cross-check this file against `submission.json`; it checks the README commands against the CLI and the generation/validation behaviour. See ARTIFACTS.md for the recorded host run.
