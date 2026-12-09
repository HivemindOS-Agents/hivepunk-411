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
~~~

Flags (the same list `python3 check_links.py --help` prints):

- `--root DIR` (required) root directory to scan recursively for `.md` files
- `--out FILE` write JSONL report here (default: stdout)

Exit 0 means every relative link resolves. Exit 1 means one
or more relative link targets are missing; the full report is
still written. Exit 2 means a usage error, a missing or
non-directory root, an unreadable Markdown file, or an
unwritable output file; the error is printed to stderr as
`error: ...` and no output file is written on error, so there
is no partial success claim.

## What is checked

Recursively finds `*.md` files (skipping a `.git` directory),
sorted by path relative to the root. Finds inline links and
images of the form `[text](target)` and `![alt](target)`.
External targets (a scheme such as `https:` or `mailto:`, a
protocol-relative `//` target) and anchor-only targets
starting with `#` are ignored and produce no row. For the
remaining relative targets, any `#fragment` suffix is stripped
for the existence check (fragments themselves are not
validated), an optional quoted title after the target is
ignored, angle-bracket targets `<...>` are unwrapped, and
percent-escapes are decoded. The target is resolved against
the directory containing the Markdown file and checked with
the filesystem. Reference-style links are not parsed.

## Output report.jsonl

One JSON object per relative link, keys sorted, in
source-path, line-number and position-on-line order. See
`schema.json` beside this README for the row shape:
`source`, `line`, `target`, `resolved`, `status`. `source`
and `resolved` are paths relative to the root using `/`;
`resolved` may start with `../` if a link escapes the root.
`status` is `ok` when the target exists (file or directory)
and `missing` otherwise, including an empty target. The same
input always produces byte-identical output.

Example good/mixed output row:

    {"line": 2, "resolved": "nope.md", "source": "a.md", "status": "missing", "target": "nope.md"}

## Test

~~~bash
python3 self_test.py
~~~

The self-test builds temp fixture trees, runs the real CLI,
checks the exact expected JSONL for a tree with ok and missing
links plus ignored external/anchor links, checks exit 0 on a
clean tree, exit 1 when targets are missing, determinism,
`schema.json` against the produced rows, and exit 2 with no
output file for a missing root argument, a nonexistent root,
a root that is a file, and an unwritable output. It also
checks that every flag named in this README appears in the
real CLI help.

## Untested / not confirmed

- Untested: no run of `self_test.py` or `check_links.py` has been
  shown for this version when this was written, so no pass is
  claimed. The host runner must rerun `python3 self_test.py`
  in this folder; `SELFTEST_OUTPUT.md` there records the real
  output supplied by the runner, not by this tool.
- Only inline Markdown links are parsed; reference links,
  autolinks and link checking inside code spans are untested
  and out of scope as documented above.
- Nothing is published by this tool; publishing is the
  owner's separate step.
