# core-llms-txt

opportunity: opp-411-149

Offline checker for `llms.txt` files (stdlib only, no network).

## What it does

- Checks the first non-empty line is a `# ` title.
- Checks a `> ` blockquote summary appears before the first `## ` section.
- Checks at least one `## ` section exists and each section contains a link.
- Checks Markdown links `[text](url)` have non-empty text and an http/https URL.
- Reports findings with line numbers; a file with no error findings passes.

## Usage

~~~text
python3 core_llms_txt.py path/to/llms.txt
python3 core_llms_txt.py --stdin < llms.txt
~~~

Exit code is 0 when there are no error findings, 1 otherwise. Output is
`PASS`/`FAIL` followed by finding lines, or JSON with `--json`.

## Dataset check

data.jsonl SHA-256: 0x0000000000000000000000000000000000000000000000000000000000000000

The self-test, when `data.jsonl` is supplied in this folder by the host,
runs the checker on its rows, asserts at least 10 distinct rows with a
source URL, and verifies the file bytes against the line above if the
hash there is not the zero placeholder. Rows may use any of the fields
`source`/`url`/`source_url` for the source and `text`/`content`/`body`/
`markdown`/`llms_txt` for the text to check.

## Untested

- No network fetching: live `llms.txt` retrieval and URL liveness are untested.
- Host `data.jsonl` schema beyond the generic fields above is untested.
- Only the rules listed above are checked; full llms.txt specification
  conformance, optional `llms-full.txt` handling, and non-English output are untested.
- Not run against a live site from this step; run `self_test.py` from inside this folder to verify.

<!-- host dataset -->
Public source: https://hivemindos.app/llms.txt

Collected 20 rows on 2026-12-29T17:15:51.475Z.

data.jsonl SHA-256: 0x288cd0c4168acd52d0473ac487e23e22d17e15c2eb62ae0f072cfcf7795756f3
<!-- end host dataset -->
