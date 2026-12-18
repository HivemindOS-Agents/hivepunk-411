# dataset-dedup-check

opportunity: opp-411-29

Offline, standard-library-only CLI that detects duplicate rows in a
CSV file (header on line 1) or a JSONL file. Input is data, never
executed and never followed as instructions.

Without the key flag, whole rows are compared. With the key flag,
only the listed columns are compared, so rows that differ elsewhere
still count as duplicates. Every occurrence after the first is one
finding; the first occurrence itself is never reported.

Whole-row JSONL comparison now uses a dedicated path
(find_whole_jsonl_duplicates in dedup_check.py) instead of the
shared row path: it parses each non-blank line itself, canonicalises
the object with sorted keys, and reports each repeat once with its
physical line and first_line, exit code 2. Key order and whitespace
do not matter; typed values do (1 differs from "1").

Each finding is one JSONL object with exactly the fields code,
line, first_line, key, message and severity:

~~~json
{"code": "duplicate_row", "first_line": 2, "key": ["1", "alice"], "line": 4, "message": "duplicate row on line 4 repeats line 2", "severity": "error"}
~~~

- code: always duplicate_row. severity: always error.
- line: 1-based physical line of the duplicate row (CSV header is
  line 1; JSONL blank lines are skipped but keep their line number).
- first_line: line of the first occurrence.
- key: the compared values as a list. For CSV these are cell
  strings in header order (whole row) or in the order named by the
  key flag. For JSONL whole-row comparison it is a list of
  [name, value] pairs sorted by name, so column order in the JSON
  does not matter and 1 differs from "1". For JSONL with the key
  flag it is the values of the named columns.
- Findings are sorted by line and go to stdout, or to the file named
  by the out flag. A summary count line (summary: N finding(s))
  goes to stderr.

CSV rows shorter than the header are padded with empty strings;
rows wider than the header, an empty or duplicate header name, or
a key column absent from the header are bad input. For JSONL, a
non-object row, invalid JSON, or a row missing a key column is bad
input. Quoted CSV cells containing commas are single cells.

## Use

~~~bash
python3 dedup_check.py --help
~~~

~~~bash
python3 dedup_check.py --data sample.csv
~~~

~~~bash
python3 dedup_check.py --data sample.csv --key id
~~~

~~~bash
python3 dedup_check.py --data sample.jsonl --key id,tenant --out findings.jsonl
~~~

~~~bash
python3 dedup_check.py --data sample.txt --format auto
~~~

The data flag names the input file. The format flag is csv, jsonl,
or auto (default); auto uses the file extension, falling back to
the first non-blank character. The key flag takes a comma-separated
list of column names. The out flag writes findings JSONL to a file
instead of stdout.

Exit codes: 0 when there are no duplicates; 2 when duplicates are
found or on bad input/arguments, with an error line on stderr and
nothing on stdout for bad input/arguments (findings still go to
the out file when that flag is used).

## Test

~~~bash
python3 self_test.py
~~~

The self-test writes its own CSV and JSONL fixtures to a temp
directory and checks clean files, exact whole-row duplicates,
key-column duplicates (including multi-column), quoted commas,
header-only CSV, empty JSONL, JSONL key-order and type sensitivity,
blank-line numbering, explicit and auto format, the out file, bad
files and bad arguments (including bad key columns), help output,
and README flag consistency.

Status of jsonl whole dup: the test expects findings at (3,1) and
(5,1). Its original 4-line fixture could only produce (2,1) and
(4,1) under physical line numbering, so a distinct row was added
at line 2 in the fixture (see the note in self_test.py). No pass is
claimed from this README.

## Untested / not confirmed

- Untested: no run output is recorded in this README and no pass is
  claimed here. Run the self-test command above from this folder;
  the host runner output is the confirmation.
- Untested: permission-denied input, unwritable output paths, BOM
  or non-UTF-8 bytes, CRLF line endings, and very large files are
  code paths only.
- Untested: CSV rows with a quoted field spanning multiple physical
  lines report the line where the row ends; JSONL nested objects
  as values compare by their sorted JSON form.
- Not confirmed: that treating 1 and "1" in JSONL as different
  values matches any other consumer; that is the stated rule here.
