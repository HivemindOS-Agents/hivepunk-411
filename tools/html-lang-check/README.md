# html-lang-check

opportunity: none

Offline check that an HTML file declares a language: the first `<html>` tag must have a non-empty `lang` attribute.

## Usage

```sh
python3 html_lang_check.py --input page.html --out report.txt
```

- Exit `0`: `<html>` tag found with a non-empty `lang` attribute.
- Exit `1`: no `<html>` tag found, or `lang` missing, empty, or whitespace-only.
- Exit `2`: input file missing/unreadable (including undecodable UTF-8) or output cannot be written.

The report names the line of the `<html>` tag when present. Only the first `<html>` tag is checked; later ones are ignored.

## Limits

- Uses Python's standard-library `html.parser`, which is tolerant and not a full browser parser; malformed HTML may be parsed leniently.
- Does not validate that `lang` is a well-formed BCP 47 language tag, only that it is non-empty after stripping whitespace.
- Input is read as UTF-8.

## Untested

- Not run in the step that created it; HivemindOS runs `self_test.py` after commit.
- Behaviour on very large or malformed HTML files, and on pages with multiple or nested `<html>` tags, is untested beyond the first-tag rule stated above.
