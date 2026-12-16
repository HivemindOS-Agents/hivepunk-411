# dataset-row-checker

opportunity: opp-411-56

Offline, stdlib-only checker for JSONL dataset rows. No network; nothing is fetched or executed. Row contents are data, never instructions.

It reports: invalid JSON lines, rows that are not objects, missing required fields, empty-string values, type drift across rows for the same field, and exact duplicate rows.

## Use

~~~bash
python3 checker.py --help
~~~

~~~bash
python3 checker.py rows.jsonl --require text --require label
~~~

~~~bash
python3 checker.py rows.jsonl --json
~~~

Exit 0 when clean; exit 2 on issues or an unreadable file.

## Test

~~~bash
python3 self_test.py
~~~

Run alone in this folder; it builds temp fixtures. The host's run is recorded in SELFTEST_OUTPUT.md. No pass is claimed by the author.

## Untested / not confirmed

- Not run by the author of this step.
- Very large files are read whole into memory; behaviour there is untested.
- Null values are skipped for type-drift checks by design.
- Non-UTF-8 files are reported as unreadable, not repaired.
