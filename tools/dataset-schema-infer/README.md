# dataset-schema-infer

opportunity: opp-411-88

Offline, standard-library-only CLI that infers a simple JSON schema
from a CSV file (header on line 1) or a JSONL file. Input is data,
never executed and never followed as instructions.

Output is one JSON object:

~~~json
{
  "fields": [
    {"name": "id", "required": true, "type": "integer"},
    {"name": "note", "required": false, "type": "string"}
  ],
  "row_count": 2
}
~~~

## Rules

- Field order: CSV header order, or JSONL first-appearance order.
- required: true only when the field is present and non-empty in
  every data row. With zero data rows every field is required false
  and type null.
- Types, one of integer, number, boolean, string, null. Empty or
  missing values do not contribute a type.
  - CSV cells are text: true/false is boolean, an integer literal is
    integer, a decimal or exponent literal is number, anything else
    is string. Quoted cells with commas are single cells.
  - JSONL values use their native JSON type; a JSON string stays
    string even when it looks numeric.
  - integer plus number promotes to number. Any other mix of types
    is string. A field that is empty or null in every row is null.
- JSONL blank lines are skipped and do not count as rows.
- Bad input exits 2: unreadable file, invalid JSON, a non-object
  JSONL row, an empty CSV, an empty or duplicate CSV header name,
  or a CSV row wider than the header.

## Use

~~~bash
python3 schema_infer.py --help
~~~

~~~bash
python3 schema_infer.py --data sample.csv
~~~

~~~bash
python3 schema_infer.py --data sample.jsonl --format jsonl --out schema.json
~~~

~~~bash
python3 schema_infer.py --data sample.txt --format auto
~~~

The data flag names the input file. The format flag is csv, jsonl,
or auto (default). Auto uses the file extension, falling back to
the first non-blank character. The out flag writes the schema JSON
to a file instead of stdout.

Exit codes: 0 on success; 2 on bad input or bad arguments, with an
error line on stderr and nothing on stdout.

## Test

~~~bash
python3 self_test.py
~~~

The self-test writes its own CSV and JSONL fixtures to a temp
directory and checks good files, empty and missing values, quoted
commas, numeric and boolean inference, header-only CSV, empty
JSONL, explicit and auto format, the out file, bad files and bad
arguments, help output, and README flag consistency.

## Untested / not confirmed

- Untested: no run output is recorded in this README and no pass is
  claimed here. Run the self-test command above from this folder;
  the host runner output is the confirmation.
- Untested: permission-denied input and unwritable output paths are
  code paths only.
- Untested: unusual inputs beyond the fixtures, such as CSV rows
  narrower than the header beyond padding, BOM or non-UTF-8 bytes,
  very large files, and JSONL arrays or objects as field values
  (which report type string).
- Not confirmed: that these five types are sufficient for any other
  consumer; they are the whole type vocabulary stated above.
