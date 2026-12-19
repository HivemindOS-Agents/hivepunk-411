# markdown-tab-indent-check

opportunity: none

Status: UNTESTED. The code has not been run by its author; no pass is claimed. HivemindOS runs self_test.py after commit and writes the result to SELFTEST_OUTPUT.md.

Stdlib-only Python CLI that scans Markdown files and directories (recursively, `.md` and `.markdown`) and reports `file:line` for every line that starts with a tab character. Lines inside fenced code blocks are skipped.

## Usage

~~~
python3 tab_indent_check.py PATH [PATH ...]
python3 self_test.py
~~~

Exit codes: 0 none found, 1 at least one tab-indented line, 2 a path is missing (or no path given).

## Limits

- Only a line whose first character is a tab counts; spaces followed by a tab do not.
- Fences: backtick or tilde, up to 3 leading spaces, closing fence must use the same character and at least the same length with nothing else on the line.
- Fences inside lists or blockquotes are not recognised; an unclosed fence hides the rest of the file.
- Files are read as UTF-8 with replacement for bad bytes.
- Explicit file paths are scanned whatever their extension; directories only pick up .md and .markdown.

## Untested

- Everything: the CLI and self_test.py have not been run by the author.
- Behaviour on very large files, symlink loops, and CRLF files (lines are split with splitlines).
