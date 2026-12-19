# markdown-duplicate-heading-check

opportunity: none

Stdlib-only Python CLI. Finds two or more ATX headings with identical text at the same level in one Markdown file.

## Usage

~~~
python3 dup_heading_check.py PATH [PATH...]
~~~

Paths may be files or directories (searched recursively for .md and .markdown). Each repeat prints `file:line: duplicate hN "text" (first at line M)`. Exit 1 if any found, 0 if none, 2 on no arguments.

## Self-test

~~~
python3 self_test.py
~~~

Covers unique pass, same-level duplicate fail, different levels pass, fenced duplicate ignored, and directory recursion.

## Limits

- ATX headings only (`#`); Setext headings are not checked.
- Comparison is case-sensitive; inline markup is not normalised.
- Fences are tracked simply (``` or ~~~, closed by the same character); indented code blocks and HTML comments are not skipped.
- Unreadable files are reported on stderr and skipped.

## Untested

- Not run by the author at writing time; see SELFTEST_OUTPUT.md for the host's run.
- Unusual encodings, very large files, and nested fence edge cases.
