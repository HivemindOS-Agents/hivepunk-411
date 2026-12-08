# receipt-dir-ingest

opportunity: none

Offline ingest: loads every receipt JSON file in a directory and
writes one submission object. No network; input files are data
and are never executed.

## Use

~~~bash
python3 ingest.py --from-dir fixtures/from_dir --out submission.json --name receipt-dir-ingest --version 0.1.0
~~~

If the output option is omitted, the submission is printed to
stdout. Exit 0 means written; exit 2 means unreadable/invalid
input or a usage error. The command `python3 ingest.py --help`
lists the same flags: `--from-dir`, `--out`, `--name`,
`--version` (plus the automatic help flag).

## Input directory

Files are read in sorted filename order. Only files ending in
`.json` are considered. A file may hold a single receipt object,
a `receipts` list, or a bare list. Files that cannot be read,
are not JSON, or have no usable receipt are skipped silently:
a usable receipt needs a non-empty whitespace-free `id` and a
64-hex hash under `sha256` or `hash` (a `0x` prefix is allowed,
upper-case is lowered). The hash keys are tried in order:
`sha256` first, then `hash`, so a receipt whose `sha256` is
missing or not 64-hex but whose `hash` is valid is still used.
Duplicate ids are an error, as is a directory with no usable
receipts.

## Output

The submission holds exactly `name`, `version` (semver `X.Y.Z`),
`receipts` sorted by `id`, and `receipts_sha256`, the SHA-256 of
the canonical JSON of the sorted receipts array (sorted keys,
compact separators, UTF-8). See `schema.json` for the shape.

## Limits / untested

Untested against any live leaderboard: field names, endpoints
and signatures were not confirmed, and `receipts_sha256` is a
local canonicalisation convention. Treat output as a draft.
Run `python3 self_test.py` in this folder; it builds its own
temporary fixture and compares the CLI output byte-for-byte
with expected output computed independently in the test.
