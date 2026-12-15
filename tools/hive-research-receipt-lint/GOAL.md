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
It exits 2 with a FAIL report on any violation or unreadable input.
It never fetches the source URLs.

## Tasks
- [x] receipt_lint.py: text report by default, machine report with
      the json flag, exit 0 on pass / 2 on any violation.
- [x] README.md with literal flag mentions matching the CLI.
- [x] self_test.py: runs alone in this folder with its own temp
      fixtures covering good, bad-label, missing-source,
      missing-key, wrong decidedBy, bad JSON, help and README checks.
- [ ] Host run of python3 self_test.py; no pass claimed here.

## Current step
Initial build of this folder: GOAL.md written first, then
receipt_lint.py, README.md and self_test.py. Awaiting host
self-test result (written by the host to SELFTEST_OUTPUT.md).

## Untested / not confirmed
- Untested: live/network behaviour - source URLs are only checked
  for shape, never fetched, so reachability is not confirmed.
- Untested: receipt schemas beyond the documented shape (object
  with claims list of objects carrying label and, for FACT, source).
- Not confirmed: whether other receipt producers use different
  claim/source key names beyond source/source_url/url.
