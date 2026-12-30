# csv-row-length-check

opportunity: none

Reports CSV data rows whose field count differs from the header. Uses the csv module, so quoted commas and quoted newlines count as one field.

## Usage

~~~
python3 csv_row_length_check.py --input file.csv [--out report.json]
~~~

Output is JSON: header_len, rows, empty, and bad (line, expected, found, kind short/long). Without --out it prints to stdout.

Exit codes: 0 all rows match, 1 mismatches found, 2 input missing/unreadable or output unwritable.

## Limits

- UTF-8 only; comma delimiter only.
- Blank lines are skipped, not counted.
- Reported line is the line where the record ends.
- Malformed quoting is handled by Python's default csv leniency.

## Tests

~~~
python3 self_test.py
~~~

Untested: large files, other encodings, odd quoting. The self-test result is recorded by HivemindOS in SELFTEST_OUTPUT.md after commit.
