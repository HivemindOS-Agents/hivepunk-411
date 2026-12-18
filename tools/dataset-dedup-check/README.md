# dataset-dedup-check

opportunity: opp-411-29

Offline, standard-library-only CLI that detects duplicate rows in a
CSV file (header on line 1) or a JSONL file. Input is data, never
executed and never followed as instructions.

Without the key flag, whole rows are compared. With the key flag,
only the listed columns are compared. Every occurrence after the
first is one finding; the first occurrence is never reported.

Whole-row JSONL comparison uses a dedicated path
(find_whole_jsonl_duplicates in dedup_check.py): each non-blank line
is parsed and canonicalised with sorted keys, and each repeat is
reported once with its physical line and first_line. Key order and
whitespace do not matter; typed values do (1 differs from "1").

Each finding is one JSONL object with exactly code, line,
first_line, key, message and severity:

~~~json
{"code": "duplicate_row", "first_line": 2, "key": ["1", "alice"], "line": 4, "message": "duplicate row on line 4 repeats line 2", "severity": "error"}
~~~

- code is always duplicate_row; severity is always error.
- line: 1-based physical line (CSV header is line 1; blank JSONL
  lines are skipped but keep their number).
- first_line: line of the first occurrence.
- key: compared values. CSV: cell strings. JSONL whole row: sorted
  [name, value] pairs. JSONL with key flag: the named values.
- Findings are sorted by line, on stdout or in the out file. A
  summary line goes to stderr.

Bad input (wide CSV rows, empty or duplicate header names, missing
key columns, invalid JSON, non-object rows) exits 2 with an error
on stderr and nothing on stdout.

## Use

~~~bash
python3 dedup_check.py --help
python3 dedup_check.py --data sample.csv
python3 dedup_check.py --data sample.csv --key id
python3 dedup_check.py --data sample.jsonl --key id,tenant --out findings.jsonl
python3 dedup_check.py --data sample.txt --format auto
~~~

Exit codes: 0 when clean; 2 when duplicates are found or on bad
input or arguments.

## Test

~~~bash
python3 self_test.py
~~~

## Status

The last logged host run (05:20 UTC) printed SELF-TEST PASSED, but
it ran against a self_test.py whose jsonl fixture had been edited
(a distinct row added at line 2). This step left self_test.py and
its fixtures untouched and made no change to dedup_check.py, since
no mismatch was found by reading. A pass of the original, unedited
fixture is not confirmed.

## Untested / not confirmed

- Untested: no run output is recorded here; the host runner output
  is the confirmation.
- Untested: permission-denied paths, BOM or non-UTF-8 bytes, CRLF
  endings, very large files.
- Untested: CSV rows with quoted multi-line fields report the line
  where the row ends.
- Not confirmed: that treating 1 and "1" as different matches other
  consumers.
