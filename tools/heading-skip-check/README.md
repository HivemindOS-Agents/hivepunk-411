# heading-skip-check

opportunity: none

Stdlib-only Python CLI that scans Markdown files for heading level
skips: a heading that goes more than one level deeper than the
previous heading (for example h1 followed by h3). It reports each
skip as `file:line` and exits 1 if any skip is found, 0 if clean.

## Usage

~~~sh
python3 heading_skip_check.py README.md
python3 heading_skip_check.py docs/
python3 heading_skip_check.py a.md b.md docs/
~~~

Example output:

~~~
docs/guide.md:3: heading level skip: h1 -> h3 Install
~~~

- Exit 0: no skips found.
- Exit 1: at least one skip found.
- Exit 2: usage error or missing path.

Directories are scanned recursively for `*.md` and `*.markdown` files.

## Rules

- The first heading in a file may be any level (h2 first is fine).
- Going shallower (h3 to h1) is never a skip.
- Going one level deeper (h1 to h2 to h3) is fine.
- Headings inside fenced code blocks (backtick or tilde fences)
  are ignored.

## Limits

- ATX headings only (`#` style). Setext headings (underlined with
  `===` or `---`) are not checked.
- A heading needs a space after the hashes (or nothing after them),
  following CommonMark.
- Fence detection is simple: a fence starts/ends on a line whose
  stripped text starts with three backticks or three tildes.
  Fence info strings and unclosed fences are handled only to the
  extent that lines until a closing fence are ignored.
- HTML headings are not checked.

## Self-test

~~~sh
python3 self_test.py
~~~

Covers: sequential headings pass, skipped level fails, first
heading h2 passes, and headings in code fences ignored.

## Untested

- Not tested against large real-world Markdown corpora or
  non-CommonMark dialects.
- Setext headings, HTML headings, and headings inside block quotes
  are untested and intentionally unchecked.
- Behaviour on malformed fences (mismatched lengths, nested fences)
  is untested beyond the simple cases in the self-test.
