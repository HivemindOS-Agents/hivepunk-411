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
`error: ...` and no output file is written on error, so there
is no partial success claim.

## What is checked

Recursively finds `*.md` files (skipping a `.git` directory),
sorted by path relative to the root. Fenced code blocks
are skipped, so examples inside them produce no rows.
Three link forms are parsed:

- inline `[text](target)` and images `![alt](target)`;
- reference-style `[text][id]`, collapsed `[text][]`
  (id = text) and shortcut `[id]`, resolved against
  definitions `[id]: target "title"` collected per file;
- definitions themselves, which are never reported as links.

Reference ids are compared lowercased with whitespace
collapsed. A definition may be indented up to three spaces,
may continue on an indented following line, may wrap its
target in `<...>`, and may carry an optional quoted or
parenthesized title. A reference whose id has no definition
in the same file is reported once with status
`undefined-reference`. A definition that no link in the file
uses is reported with status `unused-definition` only when
`--check-unused-definitions` is passed; without the flag it
produces no row.

External targets (a scheme such as `https:` or `mailto:`, a
protocol-relative `//` target) are ignored and produce no
row, with or without `--check-anchors`. Anchor-only targets
starting with `#` are reported with status `ok` and
`resolved` set to the source file itself. For the remaining
relative targets, any `#fragment` suffix is stripped for the
existence check, an optional quoted title after the target
is ignored, angle-bracket targets `<...>` are unwrapped,
and percent-escapes are decoded. The target is resolved
against the directory containing the Markdown file and
checked with the filesystem.

## Anchors (--check-anchors)

With `--check-anchors`, when a relative target names a `.md`
file that exists and carries a `#fragment`, the fragment is
compared against the GitHub-style slugs of that file's
headings: lowercased, inline code and HTML tags stripped,
punctuation removed, spaces turned into hyphens, and a
repeated slug suffixed `-1`, `-2`, ... Explicit `<a name>`
or `<a id>` anchors also count, and the reserved fragments
`#top` and `#readme` are accepted. A fragment that matches
none of these is reported with status `missing-anchor`. A
target that does not exist keeps status `missing` and no
anchor check is attempted. Without the flag, fragments are
stripped and never checked.

## Output report.jsonl

One JSON object per reported link or definition, keys sorted,
in source-path, line-number and position-on-line order, with
unused-definition rows appended after the links of each file.
A tree whose only rows would be ok inline links produces
empty output at exit 0; reference rows are always reported.
See `schema.json` beside this README for the row shape:
`source`, `line`, `target`, `resolved`, `status`, plus the
optional `reference` id on reference rows. `source` and
`resolved` are paths relative to the root using `/`;
`resolved` may start with `../` if a link escapes the root.
`status` is `ok` when the target exists (file or directory),
`missing` when it does not (including an empty target),
`undefined-reference` for a reference id with no definition,
`unused-definition` for an unused definition, and
`missing-anchor` for a fragment that matches no heading slug.
The same input always produces byte-identical output.

Example good/mixed output row:

    {"line": 2, "resolved": "nope.md", "source": "a.md", "status": "missing", "target": "nope.md"}

## Test

~~~bash
python3 self_test.py
~~~

The self-test builds temp fixture trees, runs the real CLI,
checks the exact expected JSONL for a tree with ok and missing
links plus ignored external/anchor links, checks exact output
for reference-style, collapsed and shortcut links, an
undefined reference, an unused definition with and without
`--check-unused-definitions`, a heading-slug anchor hit, a
missing anchor, a duplicate-heading slug suffix, a reserved
`#top`, and a link to a missing `.md` file with a fragment,
checks exit 0 on a clean tree, exit 1 when anything is wrong,
determinism, `schema.json` against the produced rows, and
exit 2 with no output file for a missing root argument, a
nonexistent root, a root that is a file, and an unwritable
output. It also checks that every flag named in this README
appears in the real CLI help.

## Untested / not confirmed

- Untested: no run of `self_test.py` or `check_links.py` has
  been shown for this version when this was written, so no
  pass is claimed. The host runner must rerun
  `python3 self_test.py` in this folder; `SELFTEST_OUTPUT.md`
  there records the real output supplied by the runner, not by
  this tool.
- The heading-slug rules are reimplemented from documented
  GitHub behaviour; they are not confirmed against GitHub's
  own slugger. Untested cases: setext headings,
  headings inside HTML blocks, footnote-style definitions,
  CRLF files, and non-ASCII slug folding.
- Shortcut references can be ambiguous with ordinary bracketed
  prose; the parser skips a bracketed run that overlaps an
  inline or full reference link on the same line, but a
  bracket pair used purely as prose may still produce a row.
- Nothing is published by this tool; publishing is the
  owner's separate step.
