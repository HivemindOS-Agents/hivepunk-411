# html-button-text-check

opportunity: none

Reports `<button>` elements whose text is empty or whitespace-only (including `&nbsp;`).
Text inside nested elements such as `<span>` counts.

## Usage

~~~
python html_button_text_check.py --input page.html [--out report.txt]
~~~

Exit codes: 0 all buttons have text (or no buttons), 1 at least one empty button, 2 input missing/unreadable (or output unwritable).

## Limits

- Text only: an icon button named by `aria-label`, `title`, or an `<img alt>` is still reported as empty.
- Does not look at `<input type=button>` or role=button.
- Content inside `<script>`/`<style>` in a button is counted as text.
- A new `<button>` before a closing tag ends the previous one.
- Line numbers are the opening tag's line.

## Untested

The self-test (`self_test.py`) was written but not run by the author; HivemindOS runs it after commit. Large files and non-UTF-8 encodings are untested.
