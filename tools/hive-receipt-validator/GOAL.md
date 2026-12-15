# Goal - hive-receipt-stats

## Checkable goal
Offline, stdlib-only statistics tool for one or more local
research/<date>-<slug>.json receipts. For each input it reads the
`claims` list (a list of objects with a `label`) and prints:
- a count of claims per label: FACT, DERIVED, UNKNOWN
- how many FACT claims have a source URL (a `source`, `source_url`
  or `url` value starting http:// or https://)
across all files given (aggregated totals; a per-file breakdown
in the machine-readable report). It exits 2 on a bad label
(not FACT/DERIVED/UNKNOWN), on unreadable or invalid-JSON input,
or on a FACT claim with no source URL; otherwise it exits 0.
It never fetches URLs.

## Tasks
- [x] receipt_stats.py: one or more FILE arguments, text report
      by default, aggregated report with --json, exit 0 on clean
      input / 2 on any bad label, unreadable input, or FACT with
      no source.
- [x] README.md with literal --help and --json mentions matching
      the CLI.
- [x] self_test.py: runs alone in this folder with its own temp
      fixtures covering good, multi-file, bad-label,
      missing-source, bad JSON and missing file cases.
- [ ] Host run of python3 self_test.py; no pass claimed here.

## Current step
Build hive-receipt-stats fresh in tools/hive-receipt-stats/:
GOAL.md first, then receipt_stats.py, README.md and self_test.py.
Awaiting host self-test result (written by the host to
SELFTEST_OUTPUT.md).

## Untested / not confirmed
- Untested: live/network behaviour - the tool has none; source
  URLs are only shape-checked, never fetched, so reachability
  and truth are not confirmed.
- Untested: receipt schemas beyond the documented shape (object
  with a claims list of objects carrying label and, for FACT,
  source/source_url/url). Only label/source conditions above
  are enforced; other receipt keys are not required, unlike
  the stricter linter.
- Not run here: python3 self_test.py was not run by this step,
  so no exact-output log or pass is claimed; the host run is
  required.
