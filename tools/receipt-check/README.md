# receipt-check

opportunity: none

Stdlib-only validator for `research/<date>-<slug>.json` receipts. Checks: filename matches `<date>-<slug>.json` with a real calendar date (and `date`/`slug` fields, if present, match it), non-empty `thesis`, a non-empty `claims` list where every claim object carries a `label` and a `source`, non-empty `risks` and `unknowns`, a non-empty what-would-change-mind field, and `decidedBy == "agent"`. Writes a JSON report. No network at import; receipt text is data, never executed. Field aliases are accepted (e.g. `whatWouldChangeMind`, `decided_by`).

## Files (exactly 3)

- `receipt_check.py` - validator (`validate_receipt`, `check_file`, `build_report`, `write_report`, `collect`, `main`).
- `self_test.py` - run-alone, offline self-test with inline fixtures.
- `README.md` - this file.

## Usage

~~~bash
python3 receipt_check.py research/2026-12-04-my-study.json --output receipt_report.json
python3 receipt_check.py research/            # a whole directory
python3 receipt_check.py --dir research --output receipt_report.json
python3 self_test.py                             # self-test, no network
~~~

Exit codes: 0 all receipts valid, 1 some invalid, 2 cannot read/write or no files. The report shape is `{"tool": "receipt-check", "count": N, "valid_count": M, "reports": [{"path", "valid", "checks", "errors", "warnings", "checked_at"}]}`.

## ARTIFACTS.md entry

- Path: `tools/receipt-check/`
- Test command: `python3 self_test.py` (run alone in this folder)
- Result: not run by me; see SELFTEST_OUTPUT.md written by host runner.
- Checked: offline fixtures only (a fully valid receipt, and broken ones missing thesis/sources/labels/decidedBy, a bad filename/date, unparseable JSON, CLI exit codes and directory mode).

## What is untested

Real `research/` receipts from this repo were not confirmed from this build environment, so the exact field names of real receipts, any additional required fields, slug charset rules, and directory contents are untested. Tune `ALIASES`/`CLAIM_*` if real receipts use different names. No live files were read or written outside temp dirs in tests.
