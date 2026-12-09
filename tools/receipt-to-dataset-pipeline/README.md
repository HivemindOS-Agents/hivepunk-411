# receipt-to-dataset-pipeline

Builds a deterministic `dataset.jsonl` from a directory of
receipt JSON files, in one command. Offline; input files are
data and are never executed. Standard library only. This tool
is standalone: the ingest and export logic lives in
`pipeline.py` in this folder.

## Use

~~~bash
python3 pipeline.py --from-dir receipts --out dataset.jsonl
python3 pipeline.py --from-dir receipts --out dataset.jsonl --submission submission.json --name demo --version 0.1.0
python3 pipeline.py --from-dir receipts --name demo --version 0.1.0
~~~

Flags (the same list `python3 pipeline.py --help` prints):

- `--from-dir DIR` (required) directory of receipt JSON files
- `--out FILE` write dataset JSONL here (default: stdout)
- `--submission FILE` also write the intermediate submission JSON here
- `--name NAME` submission name (default: `receipt-dir-ingest`)
- `--version X.Y.Z` submission version, semver (default: `0.1.0`)

Exit 0 means success. Exit 2 means a usage error, a missing or
non-directory `--from-dir`, no usable receipts, a duplicate
receipt id, a bad version, or an unwritable output file; the
error is printed to stderr as `error: ...` and no output file
is written on error.

## Input receipts

Each `*.json` file in the directory may be a single receipt
object, a list of receipts, or an object with a `receipts`
list. A usable receipt needs a non-empty `id` with no
whitespace and a hash under `sha256` or `hash`; hashes are
normalised by stripping whitespace, lowercasing, and removing
a leading `0x`. Non-JSON files, broken JSON, and unusable
items are skipped. Receipts are sorted by `id`, so output does
not depend on filename order or run timing. Duplicate ids are
an error.

## Output dataset.jsonl

One JSON object per line, one row per receipt, keys sorted.
See `schema.json` beside this README for the exact row shape:
`id`, `sha256`, `submission`, `version`, `receipts_sha256`,
`receipt_index`, `receipt_count`. `receipts_sha256` is the
SHA-256 of the canonical receipts list (objects with exactly
`id` and `sha256`, sorted by id, JSON with sorted keys and
separators `(',', ':')`, UTF-8). The same input always
produces byte-identical output.

Example good output (hash shortened here for display):

    {"id": "receipt-a", "receipt_count": 3, "receipt_index": 0, "receipts_sha256": "<64-hex>", "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", "submission": "demo", "version": "0.1.0"}

`expected_output.txt` beside this README is that example in
full for the self-test's 3-receipt fixture with `--name demo`
and the default version: all three rows are written out, with
`receipts_sha256` shortened to `<64-hex>` as above. The
self-test substitutes the canonical hash it computes
independently for that placeholder before comparing, so the
comparison is exact apart from that documented shortening.

## Test

~~~bash
python3 self_test.py
~~~

The self-test builds a temp 3-receipt fixture directory
(filename order differs from id order), runs the real CLI,
checks exit codes and exact output (including the canonical
hash computed independently in the test), checks the produced
rows match `expected_output.txt` exactly (with the placeholder
above substituted), checks determinism across runs, checks
error exits, checks `schema.json` keys, patterns and bounds
against the produced rows, and checks that every flag named in
this README appears in the real CLI help.

## Untested / not confirmed

- Untested: no run of `self_test.py` or `pipeline.py` has been
  shown for this version when this was written, so no pass is
  claimed. The host runner must rerun `python3 self_test.py`
  in this folder; `SELFTEST_OUTPUT.md` records the real output.
- Row shape and the `receipts_sha256` convention come from the
  local pipeline tools only, not confirmed against any live
  benchmark or dataset service.
- Nothing is published by this tool; publishing is the owner's
  separate step.
