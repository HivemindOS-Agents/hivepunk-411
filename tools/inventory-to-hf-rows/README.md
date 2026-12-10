# inventory-to-hf-rows

opportunity: none

Converts inventory JSONL rows into HF-ready JSONL rows with a
stable prompt/instruction field. Offline, standard library
only. Input is data and is never executed.

## Input

One JSON object per line, with exactly these fields:

    {"category": "catA", "file_count": 3, "has_self_test": true, "id": "catA/task1", "title": "Alpha Task"}

- `id`, `title`, `category`: non-empty strings
- `has_self_test`: boolean
- `file_count`: integer >= 0

Blank lines are ignored. Duplicate `id` values are an error.

## Use

~~~bash
python3 inventory_to_hf_rows.py --input inventory.jsonl
python3 inventory_to_hf_rows.py --input inventory.jsonl --out hf_rows.jsonl
cat inventory.jsonl | python3 inventory_to_hf_rows.py
~~~

Flags (the same list the CLI help prints):

- `--input FILE` read inventory JSONL from FILE (default: stdin)
- `--out FILE` write JSONL here instead of stdout

Exit 0 means at least one row was emitted. Exit 1 means the
input was valid but empty (no rows; empty output). Exit 2
means malformed JSONL, missing/extra fields, wrong types,
a duplicate id, or an IO error; the error goes to stderr as
`error: ...` and no output file or stdout output is written.

## Output rows

One JSON object per input row, rows sorted by `id`, keys
sorted. See `schema.json` beside this README. The original
five fields are preserved and two fields are added:

    {"category": "catA", "file_count": 3, "has_self_test": true, "id": "catA/task1", "instruction": "Describe task catA/task1: Alpha Task [category: catA; has_self_test: true; file_count: 3]", "prompt": "Describe task catA/task1: Alpha Task [category: catA; has_self_test: true; file_count: 3]", "title": "Alpha Task"}

- `prompt` and `instruction`: identical text from one stable
  template built only from the row's own id, title, category,
  has_self_test and file_count. No content beyond those
  values and the template labels is invented.

## Test

~~~bash
python3 self_test.py
~~~

The self-test builds temp fixtures, runs the real CLI via
file and via stdin, checks the exact expected JSONL, schema
conformance, empty-input exit 1, and exit 2 with no output
file for malformed JSON, missing/extra fields, wrong types,
duplicate ids, a missing input file and an unwritable
output, plus README/help flag agreement.

## Untested / not confirmed

- Untested: no run of `self_test.py` or
  `inventory_to_hf_rows.py` has been shown for this version
  when this was written, so no pass is claimed. The host
  runner must rerun `python3 self_test.py` in this folder;
  `SELFTEST_OUTPUT.md` there records the real output supplied
  by the runner, not by this tool.
- Untested: very large inputs are streamed only at read
  level, not in fixtures; permission-denied files are handled
  as exit 2 by code path but not fixture-tested.
- Not confirmed against any external dataset/Hugging Face
  schema; the row shape is local to this tool. Nothing is
  published by this tool; publishing is the owner's separate
  step.
