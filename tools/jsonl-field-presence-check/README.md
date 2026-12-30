# jsonl-field-presence-check

opportunity: none

Offline check that every non-blank line of a JSONL file is a JSON object containing all required fields.

## Usage

~~~
python3 jsonl_field_presence.py --input data.jsonl --field name --field url [--out report.txt]
~~~

- `--field` is repeatable. Presence means the key exists; a null or empty value still counts as present.
- Reports each bad line as `line N: ...` (invalid JSON, not an object, or missing fields), then a summary.
- Blank lines are skipped and not counted.
- Exit codes: 0 all present, 1 any missing or invalid, 2 input file missing or unreadable (no --out written).

## Self-test

~~~
python3 self_test.py
~~~

Uses inline fixtures in a temp directory; no network.

## Limits

- Top-level keys only; no nested paths and no type or value checks.
- Whole file is read into memory.
- Line numbers count physical lines including blanks.

## Untested

Written without being run by the author. The result of HivemindOS's run is in SELFTEST_OUTPUT.md.
