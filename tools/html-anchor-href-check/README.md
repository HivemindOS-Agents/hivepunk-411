# html-anchor-href-check

opportunity: none

Reports `<a>` tags in an HTML file that are missing an `href` attribute or
whose `href` is empty (or only whitespace). Uses only the Python standard
library (`html.parser`). No network access; the HTML is inspected as data.

## Usage

~~~sh
python3 html_anchor_href_check.py --input page.html
python3 html_anchor_href_check.py --input page.html --out report.txt
~~~

Output lists one line per problem, with the source line number, for example:

~~~text
line 12: <a> missing href
line 30: <a> empty href
~~~

When every anchor has a non-empty `href` (including files with no anchors),
it prints `OK: all N anchor(s) have a non-empty href`.

## Exit codes

- `0` - every `<a>` tag has a non-empty `href`, or there are no `<a>` tags.
- `1` - at least one `<a>` tag is missing `href` or has an empty `href`.
- `2` - the input file is missing or unreadable, or the output file cannot
  be written.

## Limits

- Only start tags are examined; malformed markup is handled as leniently as
  `html.parser` handles it, so line numbers follow that parser.
- An `href` containing only whitespace counts as empty.
- A valueless attribute such as `<a href>` counts as empty.
- It does not check whether the `href` value is a valid URL, whether the
  target exists, or any other accessibility or SEO rules.

## Untested

- The self-test (`python3 self_test.py`) covers present, missing, empty,
  no-anchor, and missing-file cases with inline fixtures, but this step did
  not run it; HivemindOS runs it after commit and writes
  `SELFTEST_OUTPUT.md`. The result here is therefore unconfirmed.
- Very large or malformed real-world HTML files were not tested.
