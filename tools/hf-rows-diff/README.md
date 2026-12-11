# hf-rows-diff

opportunity: none

Diffs two HF-ready JSONL files and prints sorted-key JSON
with added/removed/changed/unchanged counts and sorted id
lists. Offline, standard library only. Input is data and is
never executed. It publishes nothing.

## Use

~~~bash
python3 hf_rows_diff.py --old before.jsonl --new after.jsonl
~~~

Flags (the same list the help output prints):

- `--old FILE` old/base HF-ready JSONL file
- `--new FILE` new HF-ready JSONL file to compare against --old

## Behaviour

Both files are validated fully before anything is printed:

- every non-blank line is a JSON object with exactly `id`,
  `title`, `category`, `has_self_test`, `file_count`, `prompt`,
  `instruction`; non-empty strings for
  `id`/`title`/`category`/`prompt`/`instruction`; boolean
  `has_self_test`; integer `file_count` >= 0 (booleans rejected);
  no extra fields; no duplicate `id` within a file

On success, stdout is sorted-key JSON (indent 2):

~~~json
{
  "added": {"count": 1, "ids": ["d"]},
  "changed": {"count": 1, "ids": ["b"]},
  "removed": {"count": 1, "ids": ["c"]},
  "unchanged": {"count": 1, "ids": ["a"]}
}
~~~

Definitions: added = ids only in the new file; removed = ids
only in the old file; changed = ids present in both files
with any field differing; unchanged = ids present in both
files with all fields equal. Changed never counts added or
removed ids. Row order in the files does not affect the result.

Exit codes:

- 0 ok: diff printed to stdout
- 1 both empty: both files have 0 valid rows; nothing printed
- 2 malformed: bad JSON, missing/extra field, wrong type,
  empty string, duplicate id, invalid UTF-8, missing file,
  or not a file, in either input: error on stderr as
  `error: ...` and no stdout output

One empty file and one non-empty file is exit 0, with every
id reported as added or removed.

## Test

~~~bash
python3 self_test.py
~~~

Builds temp fixtures, runs the real CLI, and checks the exact
expected JSON text for a mixed added/removed/changed/
unchanged case, row-order independence, both-empty exit 1,
one-empty exit 0, and exit 2 with no stdout for malformed
JSON, missing/extra field, wrong bool/int types, empty
string, duplicate id, missing file and invalid UTF-8 in
either input; plus schema.json agreement and README/flag
agreement.

## Untested / not confirmed

- Untested: no run of `self_test.py` or `hf_rows_diff.py` has
  been shown for this version when this was written, so no
  pass is claimed. The host runner must rerun
  `python3 self_test.py` in this folder; `SELFTEST_OUTPUT.md`
  there records the real output supplied by the runner, not
  by this tool.
- Untested: permission-denied inputs are handled by code
  paths only, not by fixtures.
- Not confirmed against any external dataset schema: the row
  schema is local to this tool family (the same validation
  used by hf-bundle-assemble and hf-dataset-export). Nothing
  is published or uploaded by this tool.
