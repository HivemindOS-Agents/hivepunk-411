# receipt-to-dataset-pipeline

opportunity: none

One command: a directory of receipt JSON files goes in, a
`dataset.jsonl` comes out. Internally it loads and normalises the
receipts, builds the submission (name, version, receipts sorted by
id, `receipts_sha256`), re-validates it, then writes one JSON Lines
row per receipt. The ingest and export logic is copied into
`pipeline.py`, so it runs alone. Offline; input files are data and
are never executed. Standard library only.

## Use

~~~bash
python3 pipeline.py --from-dir receipts/ --out dataset.jsonl --submission submission.json
~~~

Flags (the same list `python3 pipeline.py --help` prints):

- `--from-dir DIR` (required) directory of receipt JSON files
- `--out FILE` write the dataset here (default: stdout)
- `--submission FILE` also write the intermediate submission JSON
- `--name NAME` submission name (default `receipt-dir-ingest`)
- `--version X.Y.Z` semver (default `0.1.0`)

Exit 0 on success. Exit 2 for: missing directory, no usable
receipts, duplicate receipt id, bad version, unwritable output, or a
usage error. Nothing is written if a step fails before writing.

## Input rules

Files are read in sorted filename order. Only `*.json` files count;
unreadable, non-JSON and non-receipt files are skipped. A file may
hold one receipt object, a list, or an object with a `receipts` list.
A receipt needs an `id` without whitespace and a valid 64-hex value
in `sha256`, else in `hash` (the first valid one wins). A `0x` prefix
and uppercase are normalised away. Output rows follow sorted id order.

## Row fields

`id`, `sha256`, `submission`, `version`, `receipts_sha256`,
`receipt_index` (0-based), `receipt_count`.

## Fixture used by self_test.py

The self-test writes these into a temp directory (a `fixtures/`
directory is not committed yet):

- `01-zeta.json`: id `receipt-c`, sha256 `2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824`
- `02-alpha.json`: id `receipt-a`, `hash` = `0x` + uppercase of `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- `03-mid.json`: id `receipt-b`, sha256 `zz` (invalid), `hash` `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`
- `notes.txt` and `broken.json`: must be skipped

Expected: three rows in the order receipt-a, receipt-b, receipt-c,
all carrying the same `receipts_sha256`. The test computes that hash
independently.

## Example output (hashes abbreviated)

    {"id": "receipt-a", "receipt_count": 3, "receipt_index": 0, "receipts_sha256": "<submission hash>", "sha256": "e3b0c442...", "submission": "receipt-dir-ingest", "version": "0.1.0"}

## Test

~~~bash
python3 self_test.py
~~~

## Untested / not confirmed

- Untested: no run of `self_test.py` or `pipeline.py` has been shown
  for this folder, so no pass is claimed.
- No committed `fixtures/` directory or expected-output file yet; the
  expected hash needs a real run to produce.
- Row field names are from the local submission shape only, not
  confirmed against any live benchmark.
- Nothing is published by this tool.
