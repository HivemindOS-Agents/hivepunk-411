# frontmatter-unclosed-check

opportunity: none

Stdlib-only Python CLI that scans Markdown files for frontmatter that opens
with `---` on line 1 and never closes.

## Usage

~~~sh
python3 frontmatter_check.py <file-or-dir> [...]
~~~

- Pass one or more Markdown files, or directories (scanned recursively for
  `.md` files, in sorted order).
- If line 1 is exactly `---` (surrounding whitespace ignored) and no later
  line is exactly `---`, the file is reported as:

  ~~~
  path/to/file.md:1: unclosed frontmatter
  ~~~

- Exit `1` if any unclosed file is found, `0` if clean, `2` on a
  missing/unreadable path or no arguments.
- A file with no `---` on line 1 is never flagged, even if `---` appears
  later in the body (e.g. a horizontal rule).

## Self-test

~~~sh
python3 self_test.py
~~~

Covers: closed frontmatter passes, unclosed frontmatter fails (exit 1 and
`file:1` in output), no frontmatter passes, and `---` later in the body is
not flagged. It also checks mixed sets and directory scanning. It uses only
temporary files it creates itself; no network.

## Limits

- Only `---` counts as a closing line; `...` (YAML document end) is not
  treated as a close.
- The YAML inside frontmatter is not parsed or validated; this only checks
  that a closing line exists.
- A file whose frontmatter is closed but has an empty body still passes.
- Line 1 must be the opening fence: a leading blank line or BOM means no
  frontmatter is detected.

## Untested

- Files with non-UTF-8 bytes (read with replacement characters; behaviour
  on binary files is untested).
- CRLF line endings beyond whitespace stripping, symlinks, very large
  files, and files with no trailing newline.
- The host runner result: run `python3 self_test.py` in this folder and
  commit only this folder with its logged output; no pass is claimed here
  until that logged run exists.
