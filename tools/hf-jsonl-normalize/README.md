# hf-jsonl-stats

opportunity: none

Validates HF-ready JSONL and prints sorted-key JSON summary
stats to stdout. Offline, standard library only. Input is
data and is never executed. It publishes nothing.

## Use

~~~bash
python3 hf_jsonl_stats.py --input data.jsonl
~~~

Flags (the same list the help output prints):

- `--input FILE` HF-ready JSONL file to validate and summarize

## Behaviour

The input is validated fully, in memory, before anything is
printed:

- every non-blank line is a JSON object with exactly `id`,
  `title`, `category`, `has_self_test`, `file_count`, `prompt`,
  `instruction`; non-empty strings for
  `id`/`title`/`category`/`prompt`/`instruction`; boolean
  `has_self_test`; integer `file_count` >= 0 (booleans rejected);
  no extra fields; no duplicate `id`

On success, stdout is sorted-key JSON (indent 2):

~~~json
{
  "categories": {"alpha": 2, "beta": 1},
  "file_count": {"max": 5, "min": 0, "sum": 8},
  "has_self_test": {"false": 1, "true": 2},
  "rows": 3
}
~~~

Fields: `rows` is the valid row count; `categories` maps each
category to its row count, keys sorted; `has_self_test` counts
rows by boolean value under `"true"` and `"false"` keys;
`file_count` gives min, max and sum of `file_count` over all
rows. Row order in the input does not affect the stats.
Blank lines are skipped.

Exit codes:

- 0 ok: stats printed to stdout
- 1 valid-but-empty: 0 valid rows; silent, no output (so file_count min/max/sum are never emitted as null)
- 2 malformed: bad JSON, non-object line, missing/extra field, wrong type, empty string, negative file_count, duplicate id, invalid UTF-8, missing input, or input not a file: error on stderr as `error: ...` and no stdout output

## Test

~~~bash
python3 self_test.py
~~~

Builds temp fixtures, runs the real CLI, and checks the exact
expected JSON text for a multi-category mixed fixture and a
single-row fixture, row-order independence, blank-line
skipping, empty input exit 1 silent, and exit 2 with no
stdout for malformed JSON, non-object, missing/extra field,
wrong bool/int types, bool file_count, empty string, negative
file_count, duplicate id, missing input and invalid UTF-8;
plus schema.json agreement and README/flag agreement.

## Untested / not confirmed

- Untested: no run of `self_test.py` or `hf_jsonl_stats.py`
  has been shown for this version when this was written, so
  no pass is claimed. The host runner must rerun
  `python3 self_test.py` in this folder;
  `SELFTEST_OUTPUT.md` there records the real output supplied
  by the runner, not by this tool.
- Untested: permission-denied inputs are handled by code
  paths only, not by fixtures.
- Not confirmed against any external dataset schema: the row
  schema is local to this tool family (the same validation
  used by hf-bundle-assemble, hf-rows-diff and
  hf-jsonl-normalize). Nothing is published or uploaded by
  this tool.
