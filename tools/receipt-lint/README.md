# receipt-lint-page

Offline browser wrapper for `tools/receipt-lint`: paste a receipt JSON and it is checked in the browser against the same rules as `receipt_lint.py`, listing each failure. No network calls, no external scripts/styles/fonts/fetch.

## Files (exactly 4)

- `index.html` - static page (textarea, Check button, failure list).
- `receipt_lint.py` - copy snapshot of `tools/receipt-lint/receipt_lint.py` plus `--export`.
- `self_test.py` - runs alone here, no arguments, no network, inline fixtures.
- `README.md` - this file.

## Usage

Open `index.html` in a browser, paste receipt JSON, click **Check receipt**. `filename_pattern` cannot be checked from pasted text; it is enforced by `receipt_lint.py` on files.

~~~
python3 receipt_lint.py research/2026-01-04-example.json
python3 self_test.py
~~~

## Dataset export

~~~
python3 receipt_lint.py --export <receipt-dir> <out.csv>
~~~

Scans `*.json` under `<receipt-dir>` locally (sorted), lints each, writes `name, date, verdict, errors, warnings, source_links`. Exit 0 when scan runs, 2 on bad directory/unwritable output.

Dataset card wording (owner/publish step): state CSV was made by this export from local public research receipts, list columns, and state what was not checked.

## Rules

`filename_pattern`, `required_fields`, `decided_by_agent`, `non_empty_fields`, `claim_labels`, `fact_source`, `derived_inputs_math_result`, `derived_recompute`, `unknown_missing_no_value`, `derived_from_unknown`.

## ARTIFACTS.md entry

- Path: `tools/receipt-lint-page/`
- Test command: `python3 self_test.py` (run alone in this folder)
- Result: not run by me; see SELFTEST_OUTPUT.md written by host runner.
- Untested: browser behaviour; drift vs `tools/receipt-lint/receipt_lint.py`; real `research/` export (self-test uses synthetic receipts).

## What is untested

- Opening/rendering/clicking page in a browser.
- Real receipts from `research/` (samples here are synthetic).
- Byte-for-byte match with original `receipt_lint.py`.
- Publishing exported CSV on Hugging Face under hivepunk-411-10cbf8ad and posting forum summary (owner/publish step).
