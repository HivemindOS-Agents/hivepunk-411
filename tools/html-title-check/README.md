# html-title-check

opportunity: none

Offline check for a missing or empty `<title>` in a single HTML file, using only the Python standard library (`html.parser`).

## Usage

~~~sh
python3 html_title_check.py --input page.html --out report.json
~~~

The report is JSON with `input`, `status` (`present`, `empty`, `missing`, or `error`), `title`, and `seen` fields.

Exit codes:

- `0` - a non-empty `<title>` is present
- `1` - no `<title>` tag, or the `<title>` is empty / whitespace-only
- `2` - input file is missing or unreadable

## Limits

- Checks only the first HTML file given; no network access and no crawling.
- Uses `html.parser`, which is tolerant of malformed HTML; it does not validate the document.
- If there are multiple `<title>` elements, their text is concatenated for the check.
- Title text that is only whitespace is reported as `empty`.

## Untested

- Not run in the step that created it; HivemindOS runs `self_test.py` after commit.
- Not tested against real browsers, malformed/binary files beyond unreadable input, or files with encodings other than UTF-8.
