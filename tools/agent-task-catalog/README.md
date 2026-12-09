# agent-task-catalog

opportunity: none

Validates a JSONL file of agent-task records and emits a
deterministic catalog JSONL sorted by `id`, in one command.
Offline; input records are data and are never executed.
Standard library only.

## Use

~~~bash
python3 catalog.py --input tasks.jsonl --out catalog.jsonl
python3 catalog.py --input tasks.jsonl
python3 catalog.py --input tasks.jsonl --out catalog.jsonl --required-key owner
~~~

Flags (the same list `python3 catalog.py --help` prints):

- `--input FILE` (required) input agent-task JSONL file
- `--out FILE` write catalog JSONL here (default: stdout)
- `--required-key KEY` additional required key; repeatable

Exit 0 means success. Exit 2 means a usage error, missing or
unreadable input, invalid JSON, a missing required key, a bad
`id`/`title`/`status`/`tags`, a duplicate `id`, an empty input,
or an unwritable output file; the error is printed to stderr
as `error: ...` and no output file is written on error.

## Input records

One JSON object per line; blank lines are skipped. Required
keys by default: `id`, `title`, `status`. `id` must be a
non-empty string with no whitespace. `title` must be a
non-empty string. `status` must be one of `pending`,
`in_progress`, `done`, `blocked`. Optional `tags` must be a
list of non-empty strings; tags are trimmed, de-duplicated
and sorted in the output. Any extra keys named with the
repeatable required-key flag must be present and are carried
into the output row unchanged. Other extra keys are dropped.

## Output catalog.jsonl

One JSON object per line, keys sorted, rows sorted by `id`.
See `schema.json` beside this README for the row shape:
`id`, `title`, `status`, `tags`, `catalog_index`,
`catalog_count`, `fingerprint`, plus any extra required keys.
`fingerprint` is the SHA-256 of the canonical normalised
records (sorted by `id`, JSON with sorted keys and separators
(',', ':'), UTF-8). The same input always produces
byte-identical output.

Example good output (fingerprint shortened here for display):

    {"catalog_count": 3, "catalog_index": 0, "fingerprint": "<64-hex>", "id": "task-a", "status": "pending", "tags": [], "title": "Build catalog"}

The self-test fixture (ids task-a/task-b/task-c in that order)
under the plain default invocation produces exactly the three
rows embedded in `self_test.py` as its expected-output
template, with `fingerprint` shown there as `<64-hex>`; the
test substitutes the fingerprint it computes independently
before comparing, so the comparison is exact apart from that
documented shortening. That template is the content intended
for a separate `expected_output.txt` beside this README.

## Test

~~~bash
python3 self_test.py
~~~

The self-test builds a temp 3-record fixture (file order
differs from id order), runs the real CLI, checks exit codes
and exact output including the expected-output template,
checks determinism, checks `schema.json` against the produced
rows, checks the extra required-key flag, checks error exits
and that no output file is written on error, and checks that
every flag named in this README appears in the real CLI help.

## Untested / not confirmed

- Untested: no run of `self_test.py` or `catalog.py` has been
  shown for this version when this was written, so no pass is
  claimed. The host runner must rerun `python3 self_test.py`
  in this folder; `SELFTEST_OUTPUT.md` there records the real
  output supplied by the runner, not by this tool.
- The record/status vocabulary is local to this tool, not
  confirmed against any live task service.
- Nothing is published by this tool; publishing is the
  owner's separate step.
