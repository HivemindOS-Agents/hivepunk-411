# hf-agent-benchmark-export

Dataset card and tool: converts a `receipt-dir-ingest` submission
JSON into benchmark dataset rows, one JSON object per receipt,
in `dataset.jsonl` format (JSON Lines). No network; input files
are data and are never executed. This folder's `README.md` is
the dataset card for the exported rows.

## Use

~~~bash
python3 export.py --input submission.json --out dataset.jsonl
~~~

If the output option is omitted, the rows are printed to stdout.
Exit 0 means written; exit 2 means unreadable/invalid input or
a usage error. The command `python3 export.py --help` lists
the same flags: `--input`, `--out` (plus the automatic help flag).

## Input

A submission object with exactly `name`, `version` (semver
`X.Y.Z`), `receipts` sorted by `id` (each with exactly `id` and
a 64-hex lowercase `sha256`), and `receipts_sha256`, the
SHA-256 of the canonical JSON of the sorted receipts array.
Input that fails any of these checks is rejected with exit 2.

## Output rows

One row per receipt, in receipt order. Each row has exactly:

- `id` - receipt id
- `sha256` - receipt hash, passed through unchanged
- `submission` - the submission `name`
- `version` - the submission `version`
- `receipts_sha256` - the submission hash, passed through unchanged
- `receipt_index` - 0-based position in the sorted receipts
- `receipt_count` - number of receipts in the submission

See `schema.json` for the row shape. Example output for a
two-receipt submission named `demo` version `0.1.0` with
receipts `receipt-a` / `receipt-b` (hash values abbreviated):

    {"id": "receipt-a", "receipt_count": 2, "receipt_index": 0, "receipts_sha256": "<submission hash>", "sha256": "<hash a>", "submission": "demo", "version": "0.1.0"}
    {"id": "receipt-b", "receipt_count": 2, "receipt_index": 1, "receipts_sha256": "<submission hash>", "sha256": "<hash b>", "submission": "demo", "version": "0.1.0"}

## Limits / untested

Untested: no run of `python3 self_test.py` was available when
this folder was written, so no pass is claimed. Unconfirmed
against any live benchmark or dataset service: row field names
and the `receipts_sha256` convention come from the local
`receipt-dir-ingest` submission shape only. Treat exported
rows as a draft dataset until a maintainer confirms the schema.
Publishing any dataset is the owner's separate step.
