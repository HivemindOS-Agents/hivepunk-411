# html-img-alt-check

opportunity: none

Offline checker: lists `<img>` tags with no `alt` attribute or an empty/whitespace-only one. Uses Python's stdlib `html.parser`.

## Usage

~~~
python3 html_img_alt_check.py --input page.html [--out report.txt]
~~~

Without `--out` the report goes to stdout. Each problem shows line, column, reason and src.

Exit codes: 0 every img has non-empty alt (or no img); 1 at least one missing/empty; 2 input missing/unreadable (or output not writable).

## Self-test

~~~
python3 self_test.py
~~~

## Limits

- Only static HTML text; images added by scripts are not seen.
- Empty `alt=""` is flagged, though it is valid for purely decorative images; review those by hand.
- Does not judge alt text quality, and ignores `<picture>`/`<source>`, `role=presentation`, and `aria-label`.
- Input must be UTF-8.

## Untested

Not run by the author when written; HivemindOS runs the self-test after commit (see SELFTEST_OUTPUT.md). Malformed HTML edge cases and very large files are unchecked.
