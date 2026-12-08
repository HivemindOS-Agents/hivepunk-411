# hive-receipt-validator

Offline generator: turns a research receipt JSON into a
Harness Leaderboard submission object. No network; input files
are data and are never executed.

## Use

~~~bash
python3 make_submission.py receipts.json --out submission.json --name hive-receipt-validator --version 0.1.0
~~~

If `--out` is omitted the submission is printed to stdout.
Exit 0 = written, 2 = unreadable/invalid input or usage error.
`python3 make_submission.py --help` lists the same flags:
positional `INPUT.json`, `--out`, `--name`, `--version` (plus
the automatic `-h` / `--help`).

Sibling `validate.py` re-checks a written submission (or a bare
receipts list, e.g. `sample_receipts.json`) and exits 0 only when
valid. `SUBMISSION.md` describes the real output fields and the same
two commands.

## Input

One of:

- a list: `[{"id": "receipt-1", "sha256": "<64 hex>"}]`
- `{"receipts": [{"id": "receipt-1", "sha256": "<64 hex>"}]}`
- a single receipt object, optionally using `hash` instead of
  `sha256` (a `0x` prefix is allowed and stripped)

Each receipt needs a non-empty, whitespace-free `id` and a
64-hex `sha256`. Duplicate ids are rejected.

## Output

`submission.json` holds `name`, `version` (semver `X.Y.Z`),
`receipts` sorted by `id`, and `receipts_sha256`: the SHA-256
of the canonical JSON of the sorted receipts array
(`sort_keys`, compact separators, UTF-8). See `schema.json`
for the full shape. Validate the output against `schema.json`
before submitting it anywhere.

`make_submission.py` also provides `validate_object(data)`,
used by `validate.py`: it accepts a submission object only
when its keys are exactly `name`, `version`, `receipts`,
`receipts_sha256`, its receipts rebuild to themselves (unique
ids, sorted, 64-hex lowercase `sha256`), and `receipts_sha256`
matches the recomputed canonical hash. It returns a list of
errors; an empty list means valid.

## Example

Input file `receipts.json`, shown as a literal block (not a
command):

    [{"id": "receipt-1", "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}]

Running the command above writes a submission whose single
receipt keeps that `id`/`sha256` and whose `receipts_sha256`
is the SHA-256 of `[{"id":"receipt-1","sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}]`
in canonical form. `python3 self_test.py` in this folder
reproduces this example (and a two-receipt case) in a temp
directory and compares it byte-for-byte with expected output
computed independently in the test.

## Limits / untested

Untested against the real Harness Leaderboard: the submission
field names, any submission endpoint, and any required
signature were not confirmed, and `receipts_sha256` is a
local canonicalisation convention, not a confirmed upstream
requirement. Treat the output as a draft submission until a
maintainer confirms the schema. `UNKNOWN` values are not
invented here: missing or malformed hashes are rejected.
