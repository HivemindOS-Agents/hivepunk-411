# markdown-crlf-check

opportunity: none

Stdlib-only Python CLI that scans Markdown files for CRLF (`\r\n`) line endings.

## Usage

~~~
python3 crlf_check.py <file-or-dir> [...]
~~~

- Give one or more Markdown files, or directories (scanned recursively for
  `.md` / `.markdown`). A directly named file is checked regardless of suffix.
- Each CRLF-terminated line is reported as `file:line`.
- Exit `0` if no CRLF is found, `1` if any CRLF is found, `2` on a missing
  path or missing argument.

## Limits

- Only CRLF is flagged; a lone `\r` (old Mac style) is not CRLF and is ignored.
- Line numbers are 1-based, counted by `\n`. A final line without `\n` has no
  terminator and is not reported.
- Files are read as bytes; no decoding is attempted, so invalid UTF-8 does
  not crash the check.
- No autofix: it only reports. Convert with an editor or a text tool.

## Untested

- Not run by the author (per instructions); `self_test.py` covers clean LF
  pass, CRLF fail, mixed endings fail, and empty file pass, and is run by
  HivemindOS. Real-world large trees and permission errors are untested.
