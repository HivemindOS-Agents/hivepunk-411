# markdown-trailing-newline-check

opportunity: none

Stdlib-only Python CLI. Reports Markdown files that do not end with exactly one newline.

## Usage

~~~
python3 trailing_newline_check.py PATH [PATH ...]
~~~

Paths may be files or directories (searched recursively for `.md` and `.markdown`). Each failing file prints `path: reason`.

Exit codes: 0 all fine, 1 at least one file fails, 2 bad usage or missing path.

## Rules

- Missing final newline: fails.
- Two or more newlines at the end (blank last line, including only spaces or tabs): fails.
- Empty file (zero bytes): treated as OK.
- CRLF endings are accepted.

## Limits

- Only checks the file ending, not content. A file with just `\n` fails.
- Extension match is case-insensitive; other extensions are skipped unless named directly.
- Does not follow special handling for symlink loops beyond os.walk defaults.

## Self-test

`python3 self_test.py` (no network). Covers good file, missing newline, multiple blank lines, empty file, directory scan and exit codes.

## Untested

- Not yet run by me; see SELFTEST_OUTPUT.md written by HivemindOS.
- Very large files, unusual encodings, Windows paths, lone CR line endings.
