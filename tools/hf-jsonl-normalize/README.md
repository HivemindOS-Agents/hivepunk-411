# hf-jsonl-normalize

opportunity: none

Validates HF-ready JSONL and writes canonical rows sorted
by `id` with sorted JSON keys, to stdout or to a file.
Offline, standard library only. Input is data and is never
executed. It publishes nothing.

## Use

~~~bash
python3 hf_jsonl_normalize.py --input data.jsonl
python3 hf_jsonl_normalize.py --input data.jsonl --out canonical.jsonl
~~~

Flags (the same list the help output prints):

- `--input FILE` HF-ready JSONL file to validate and normalize
- `--out FILE` write canonical JSONL to this file instead of stdout

## Behaviour

The input is validated fully, in memory, before anything is
written:

- every non-blank line is a JSON object with exactly `id`,
  `title`, `category`, `has_self_test`, `file_count`, `prompt`,
  `instruction`; non-empty strings for
  `id`/`title`/`category`/`prompt`/`instruction`; boolean
  `has_self_test`; integer `file_count` >= 0 (booleans rejected);
  no extra fields; no duplicate `id`

Canonical output: rows sorted by `id`, one JSON object per
line with keys sorted, each line newline-terminated. Row
order and key order in the input do not affect the output.
Blank lines are skipped.

Exit codes:

- 0 ok: canonical rows written to stdout, or to the --out file (stdout stays empty)
- 1 valid-but-empty: 0 valid rows; silent, no output and no --out file created
- 2 malformed: bad JSON, non-object line, missing/extra field, wrong type, empty string, negative file_count, duplicate id, invalid UTF-8, missing input, input not a file, or unwritable --out: error on stderr as `error: ...` and no output; a pre-existing --out file is not truncated or created over

## Test

~~~bash
python3 self_test.py
~~~

Builds temp fixtures, runs the real CLI, and checks the exact
expected canonical text for stdout and --out output (rows
out of order with shuffled keys and blank lines), empty
input exit 1 with no file, and exit 2 with no output and no
--out file for malformed JSON, non-object, missing/extra
field, wrong bool/int types, bool file_count, empty string,
negative file_count, duplicate id, missing input, invalid
UTF-8 and unwritable --out; plus pre-existing --out
preservation, schema.json agreement and README/flag agreement.

## Untested / not confirmed

- Untested: no run of `self_test.py` or
  `hf_jsonl_normalize.py` has been shown for this version when
  this was written, so no pass is claimed. The host runner must
  rerun `python3 self_test.py` in this folder;
  `SELFTEST_OUTPUT.md` there records the real output supplied
  by the runner, not by this tool.
- Untested: permission-denied inputs and outputs, and writes
  that fail partway through a large file, are handled by code
  paths only, not by fixtures.
- Not confirmed against any external dataset schema: the row
  schema is local to this tool family (the same validation
  used by hf-bundle-assemble and hf-rows-diff). Nothing is
  published or uploaded by this tool.
