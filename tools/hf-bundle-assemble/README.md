# hf-bundle-assemble

opportunity: none

Assembles a dataset bundle directory from a validated
HF-ready JSONL file and a dataset-card README. Offline,
standard library only. Input is data and is never executed.
It publishes nothing and copies files byte-for-byte.

## Use

~~~bash
python3 hf_bundle_assemble.py --input data.jsonl --card README.md --target bundle/
~~~

Flags (the same list the help output prints):

- `--input FILE` validated HF-ready JSONL data file
- `--card FILE` dataset-card README.md with exactly one 'Rows: N' line
- `--target DIR` bundle directory to create (must not exist, or exist empty; parent must exist)

## Behaviour

Inputs are validated fully, in memory, before anything is
written:

- every non-blank input line is a JSON object with exactly
  `id`, `title`, `category`, `has_self_test`, `file_count`,
  `prompt`, `instruction`; non-empty strings for
  `id`/`title`/`category`/`prompt`/`instruction`; boolean
  `has_self_test`; integer `file_count` >= 0; no duplicate `id`
- the card contains exactly one line `Rows: N`, and `N` equals
  the non-blank row count
- the input and card are not inside the target, and the target
  does not exist, or exists as an empty directory whose parent
  exists

On success the target contains exactly two files, raw bytes
copied unchanged from the inputs (blank lines and line endings
preserved): `data.jsonl` from the input and `README.md` from
the card. If writing fails partway, a target created by this
run is removed and files written into a pre-existing empty
target are removed, so no partial bundle remains.

Exit codes:

- 0 ok: bundle assembled, silent (nothing on stdout)
- 1 empty-valid: 0 rows and `Rows: 0`; nothing is created or written
- 2 malformed rows, missing/extra field, wrong type, duplicate
  id, `Rows:` missing/duplicated/mismatched, missing input or
  card, target inside/above an input, target parent missing,
  target a file or non-empty, unreadable input, invalid UTF-8,
  or IO error while writing: error on stderr as `error: ...`,
  with no partial bundle

## Test

~~~bash
python3 self_test.py
~~~

Builds temp fixtures, runs the real CLI, and checks exact
expected bytes in the assembled bundle (including a CRLF /
blank-line fixture proving the byte-for-byte copy), entry
into a pre-existing empty target, and exit 1 / exit 2 writing
nothing for: empty-valid, Rows mismatch, missing/duplicated
`Rows:` line, malformed JSON, missing/extra field, wrong
types, empty string, duplicate id, missing input, missing
card, missing target parent, target that is a file, non-empty
target, input inside target, and invalid UTF-8; plus
`schema.json` agreement and README/flag agreement.

## Untested / not confirmed

- Untested: no run of `self_test.py` or
  `hf_bundle_assemble.py` has been shown for this version when
  this was written, so no pass is claimed. The host runner must
  rerun `python3 self_test.py` in this folder;
  `SELFTEST_OUTPUT.md` there records the real output supplied
  by the runner, not by this tool.
- Untested: permission-denied inputs and targets, and writes
  that fail partway through a large file, are handled by code
  paths plus cleanup logic only, not by fixtures.
- Not confirmed against any external dataset-card or bundle
  specification: the row schema, the `Rows: N` line and the
  bundle layout are local to this tool family. Nothing is
  published or uploaded by this tool.
