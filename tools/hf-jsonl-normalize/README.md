# hf-jsonl-normalize family

opportunity: none

Three offline, standard-library-only tools in this folder,
validating HF-ready JSONL exactly as the local
inventory-to-hf-rows schema (see schema.json): every
non-blank line is a JSON object with exactly `id`, `title`,
`category`, `has_self_test`, `file_count`, `prompt`,
`instruction`; non-empty strings for text fields; boolean
has_self_test; integer file_count >= 0 (booleans rejected);
no extra fields; no duplicate id; UTF-8 required. Input is
data and is never executed. They publish nothing.

## Use

~~~bash
python3 hf_jsonl_normalize.py --input data.jsonl [--out FILE]
python3 hf_jsonl_stats.py --input data.jsonl
python3 hf_jsonl_filter.py --input data.jsonl [--category NAME] [--has-self-test true|false]
~~~

Flags (the same list the help outputs print):

- `--input FILE` HF-ready JSONL file (all three tools)
- `--out FILE` normalize only: write canonical JSONL there instead of stdout
- `--category NAME` filter only: keep only this category, repeatable
- `--has-self-test true|false` filter only: keep only rows with this boolean value

## Behaviour

All validation happens fully, in memory, before output.

- normalize: rows sorted by id, one JSON object per line, keys sorted, to stdout or the `--out` file.
- stats: sorted-key JSON (indent 2) with `rows`, per-category counts under `categories`, `has_self_test` counts under `"true"`/`"false"`, and `file_count` min/max/sum.
- filter: matching rows canonical as normalize (sorted by id, sorted keys) to stdout. Filters combine (category AND has_self_test); with no filters all valid rows match.

Exit codes (all three tools):

- 0 ok: output produced (for filter, at least one row matched)
- 1 valid-but-empty: 0 valid rows (all tools) or 0 filter matches (filter); silent, no output and no `--out` file created or truncated
- 2 malformed: bad JSON, non-object line, missing/extra field, wrong type, empty string, negative file_count, duplicate id, invalid UTF-8, missing input, or input not a file: error on stderr as `error: ...` and no stdout output

## Test

~~~bash
python3 self_test.py
~~~

Builds temp fixtures and runs the real CLIs: exact stats,
normalize (stdout and `--out`) and filter output (no flags,
category, repeated category, has_self_test, order
independence), empty/no-match exit 1 silent, exit 2 with no
stdout for malformed cases across all three tools, plus
schema.json, README flag and exit-code agreement.

## Untested / not confirmed

- Untested: no run of `self_test.py` has been shown for this
  version when this was written, so no pass is claimed. The
  host runner must rerun `python3 self_test.py` here;
  `SELFTEST_OUTPUT.md` there records its real output.
- Untested: permission-denied inputs/writes are code paths only.
- Not confirmed against any external dataset schema: the row
  schema is local to this tool family. Nothing is published.
- Not present in the tools input for the hf-trending-audit
  repair step: that tool was not edited here.
