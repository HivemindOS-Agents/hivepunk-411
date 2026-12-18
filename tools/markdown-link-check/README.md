# markdown-link-check

opportunity: none

Checks relative links in Markdown files under a root
directory and reports missing targets, in one command.
Offline; Markdown files are data and are never executed.
Standard library only.

## Use

~~~bash
python3 check_links.py --root docs
python3 check_links.py --root docs --out report.jsonl
python3 check_links.py --root docs --check-anchors
python3 check_links.py --root docs --check-anchors --check-unused-definitions
~~~

Flags (the same list `python3 check_links.py --help` prints):

- `--root DIR` (required) root directory to scan recursively for `.md` files
- `--out FILE` write JSONL report here (default: stdout)
- `--check-anchors` also verify `#fragment` targets against GitHub-style heading slugs in the target `.md` file
- `--check-unused-definitions` also report reference definitions that no link uses

Exit 0 means every reported row has status `ok` (a clean
inline-only tree reports no rows). Exit 1 means
one or more rows have status `missing`,
`undefined-reference`, `missing-anchor`, or (with
`--check-unused-definitions`) `unused-definition`; the full
report is still written. Exit 2 means a usage error, a missing
or non-directory root, an unreadable Markdown file, or an
unwritable output file; the error is printed to stderr as
`error: ...` and no output file is written on error.

## What is checked

Recursively finds `*.md` files (skipping `.git`), sorted by
path relative to the root. Fenced code blocks are skipped.
Link forms parsed: inline `[text](target)` and images,
reference-style `[text][id]`, collapsed `[text][]`, shortcut
`[id]`, and definitions `[id]: target "title"` (never reported
as links). Reference ids compare lowercased, whitespace
collapsed.

External targets (a scheme such as `https:` or `mailto:`, or
`//`) produce no row. Anchor-only `#...` targets are reported
`ok` with `resolved` set to the source file. Other targets
have any `#fragment` stripped, `<...>` unwrapped, titles
ignored, percent-escapes decoded, and are resolved against the
Markdown file's directory and checked on the filesystem.

## Anchors (--check-anchors)

For an existing `.md` target with a `#fragment`, the fragment
is compared with GitHub-style heading slugs (lowercase, code
and HTML stripped, punctuation removed, spaces to hyphens,
repeats suffixed `-1`, `-2`), explicit `<a name>`/`<a id>`
anchors, and the reserved `#top` and `#readme`. No match gives
status `missing-anchor`. A missing file stays `missing`.

## Output

One JSON object per row, keys sorted, ordered by source path,
line and position; unused-definition rows follow each file's
links. Keys: `source`, `line`, `target`, `resolved`, `status`,
plus optional `reference`. See `schema.json`. A tree whose
only rows would be ok inline links prints nothing and exits 0;
reference rows are always printed. Same input gives
byte-identical output.

Example row:

    {"line": 2, "resolved": "nope.md", "source": "a.md", "status": "missing", "target": "nope.md"}

## Test

~~~bash
python3 self_test.py
~~~

The self-test builds temp trees, runs the real CLI and compares
exact JSONL, exit codes, determinism, schema and error cases,
and checks that README flags appear in `--help`.

## Status of the inline-links check

The check 'inline links exact output, exit 1' was reported as
failing. A by-hand trace (see `TRACE.md`) of `check_links.py`
against its fixture found no mismatch, so no code was changed
in this step. This is a reading of the code, not a run. If the
check still fails on the host, the exact expected and actual
lines are needed to locate the difference.

## Untested / not confirmed

- Untested: no run of `self_test.py` or `check_links.py` is
  shown for this version, so no pass is claimed. Only a host
  run in `SELFTEST_OUTPUT.md` showing SELF-TEST PASSED counts.
- Heading-slug rules are reimplemented from documented GitHub
  behaviour, not confirmed against GitHub. Untested: setext
  headings, HTML blocks, footnote definitions, CRLF files,
  non-ASCII slug folding.
- Shortcut references can collide with bracketed prose and may
  produce a stray row.
- Nothing is published by this tool.
