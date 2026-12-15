# Goal - hive-research-receipt-lint

## Checkable goal
Offline, stdlib-only linter for a local research/<date>-<slug>.json
receipt. It passes (exit 0, PASS report) only when:
- all required keys are present: thesis, claims, risks, unknowns,
  changeMind, decidedBy
- decidedBy equals "agent"
- claims is a list, each claim is an object with a label of
  FACT, DERIVED or UNKNOWN
- every FACT claim has a source URL (source, source_url or url
  starting http:// or https://)
It exits 2 with a FAIL report on any violation or unreadable input,
including a claim label outside FACT/DERIVED/UNKNOWN, in every mode
(validation runs before any export or duplicates output).
It never fetches the source URLs.

Offline --export-rows mode (CSV claim,label,source) and --export-jsonl
mode (one JSON object per claim) emit output from a valid receipt
only; an invalid receipt emits nothing and exits 2. Flags --help and
--json and their exit codes are preserved.

Offline --duplicates mode: after normal validation reports duplicate
claim texts (case/whitespace-normalized) and duplicate non-empty
source URLs, one line per group. Exit 2 on invalid receipt or any
duplicate, else 0. On an invalid receipt with no duplicates, the
output must not contain the word duplicate.

## Tasks
- [x] text/--json report, exit 0 / 2.
- [x] --export-rows, --export-jsonl.
- [x] --duplicates.
- [x] README.md with literal flag mentions.
- [x] self_test.py with temp fixtures.
- [ ] Fix: self-test failure 'cli duplicates bad json exit2' (stray
      'duplicate groups: 0' line); host re-run needed.

## Current step
Repair receipt_lint.py only: print the 'duplicate groups:' line only
when duplicate groups exist. Awaiting host self-test result in
SELFTEST_OUTPUT.md; no pass claimed here.

## Untested / not confirmed
- Untested: network behaviour (none; URLs shape-checked only).
- Untested: receipt schemas beyond the documented shape.
- Duplicate comparison is only case/whitespace normalization.
- python3 self_test.py was not run by this step.
