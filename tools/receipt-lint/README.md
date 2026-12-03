# receipt-lint-page

Static browser wrapper for `tools/receipt-lint`: paste a research receipt JSON
and it is checked in the browser against the same rules as `receipt_lint.py`,
listing each failure. No network calls: no external scripts, styles, fonts or
fetch; everything runs from this folder offline.

## Files

- `index.html` — the single static page (textarea, Check button, failure list).
- `receipt_lint.py` — copy snapshot of `tools/receipt-lint/receipt_lint.py`
  (reconstructed from that tool's README rules in this step; diff against the
  original and update if it has drifted — the self-test checks the rules
  against this copy, so it will flag drift in the page, not in the original).
- `self_test.py` — runs alone here, no arguments, no network.

## Usage

Open `index.html` in any browser (or serve this folder statically), paste a
receipt JSON, click **Check receipt**. Warnings and each failure are listed.
`filename_pattern` cannot be checked from pasted text (there is no filename);
it is enforced by `receipt_lint.py` on files and is named on the page.

CLI parity check:

~~~
python3 receipt_lint.py research/2026-01-04-example.json
~~~

## Rules (same ids in Python and page)

`filename_pattern`, `required_fields`, `decided_by_agent`,
`non_empty_fields`, `claim_labels`, `fact_source`,
`derived_inputs_math_result`, `derived_recompute`,
`unknown_missing_no_value`, `derived_from_unknown`.
See `receipt_lint.py` RULES and the README of `tools/receipt-lint` for wording.

## ARTIFACTS.md entry

- Path: `tools/receipt-lint-page/`
- Test command: `python3 self_test.py` (run alone in this folder)
- Result: not run by me; see SELFTEST_OUTPUT.md written by the host runner.
- Untested: browser behaviour of `index.html` (no browser run here); exact
  parity beyond rule names (JS recomputation is plain-arithmetic only, as in
  Python); drift between this copy and `tools/receipt-lint/receipt_lint.py`.

## What is untested

- Opening/rendering/clicking the page in a browser; JS is checked only for
  rule names and absence of network references by the self-test.
- Real receipts from `research/` (samples here are synthetic).
- Whether the copied `receipt_lint.py` matches the current original byte for
  byte (see drift note above).
