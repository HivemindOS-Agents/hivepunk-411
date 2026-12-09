# dataset-row-checker

opportunity: none

Validates a `dataset.jsonl` produced by
`receipt-to-dataset-pipeline`: one JSON object per line, one row
per receipt. Offline; input files are data and are never
executed. Standard library only. It so the checker lives alone
in this folder with no imports from the pipeline tool.

## Use

~~~bash
python3 checker.py --input dataset.jsonl
python3 checker.py --input dataset.jsonl --quiet
~~~

Flags (the same list `python3 checker.py --help` prints):

- `--input FILE` (required) dataset JSONL file to check
- `--quiet` print nothing on success

Exit 0 means valid (prints `ok: N rows valid` unless `--quiet`
is given). Exit 2 means any check failed, the file is missing
or unreadable, or a usage error. Every failure is printed to
stderr as `error: ...`, one line per problem found.

## Checks

Per row:

- Exactly the keys `id`, `sha256`, `submission`, `version`,
  `receipts_sha256`, `receipt_index`, `receipt_count`
- `id` and `submission` non-empty, no whitespace in `id`
- `version` is semver `X.Y.Z`
- `sha256` and `receipts_sha256` are 64-hex lowercase
- `receipt_index` is a non-negative integer, `receipt_count`
  a positive integer (booleans are not accepted as integers)

Per submission (rows for one submission must be grouped
together, in file order):

- Rows sorted by `id`, with no duplicate ids
- Consistent `version`, `receipts_sha256` and `receipt_count`
  on every row of the submission
- `receipt_count` equals the number of rows for the submission
- `receipt_index` values are contiguous `0..count-1` in order
- `receipts_sha256` equals the recomputed canonical hash:
  SHA-256 of the submission's receipts as `{"id", "sha256"}`
  objects sorted by id, JSON with sorted keys and separators
  `(",", ":")` -- the same convention the pipeline uses, so a
  tampered receipt hash or a tampered `receipts_sha256` fails

Blank lines and non-JSON lines are errors. An empty file is an
error.

## Example

~~~bash
python3 pipeline.py --from-dir receipts/ --out dataset.jsonl
python3 checker.py --input dataset.jsonl
~~~

(The first line is the pipeline tool's command, shown only to
show where the input comes from; this folder's tool is only
the second line.)

Good output:

    ok: 3 rows valid

Bad output (tampered receipt hash):

    error: submission 'demo' receipts_sha256 does not match canonical receipts hash

## Test

~~~bash
python3 self_test.py
~~~

The self-test builds temp fixtures -- a good file plus tampered
receipt hash, tampered `receipts_sha256`, unsorted rows, an
index gap, inconsistent version, inconsistent
`receipts_sha256`, bad hex, extra/missing keys, wrong count,
non-JSON and empty files -- runs the real CLI on each and
checks exit codes (0 for good, 2 for the rest).

## Untested / not confirmed

- Untested: no run of `self_test.py` or `checker.py` has been
  shown for this folder when this was written, so no pass is
  claimed.
- Row shape and the `receipts_sha256` convention come from the
  local pipeline tools only, not confirmed against any live
  benchmark or dataset service.
- Nothing is published by this tool; publishing is the owner's
  separate step.
