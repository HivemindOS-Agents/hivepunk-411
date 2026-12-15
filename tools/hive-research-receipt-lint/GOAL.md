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

Offline --export-rows mode, from a valid receipt only, emits one
CSV row per claim with header claim,label,source (source taken
from source, source_url or url, else empty). An invalid receipt
emits no CSV rows and keeps the existing exit 2 behaviour.
Existing flags --help and --json and their exit codes are preserved.

Offline --export-jsonl mode, from a valid receipt only, emits one
JSON object per claim with keys claim,label,source (source taken
from source, source_url or url, else empty), one object per line.
An invalid receipt emits no JSONL lines and keeps the existing
exit 2 behaviour. Existing flags --help, --json and
--export-rows and their exit codes are preserved.

Offline --duplicates mode: after normal receipt validation it
reports duplicate claim texts (compared after case-folding and
collapsing/stripping whitespace; empty claim texts ignored) and
duplicate non-empty source URLs (source/source_url/url, stripped;
empty sources ignored), one line per duplicate group, in order of
first occurrence. It exits 2 on an invalid receipt or on any
duplicate group, and 0 otherwise. With --duplicates together with
--json it reports duplicates in the JSON object; together with an
export flag it reports duplicates instead of emitting an export.
Existing flags --help, --json, --export-rows and --export-jsonl
and their behaviour when used without --duplicates are preserved.

## Tasks
- [x] receipt_lint.py: text report by default, machine report with
      the json flag, exit 0 on pass / 2 on any violation.
- [x] receipt_lint.py: --export-rows CSV (claim,label,source) from
      a valid receipt only; no CSV and exit 2 on any violation.
- [x] receipt_lint.py: --export-jsonl JSONL (claim,label,source)
      from a valid receipt only; no JSONL and exit 2 on violation.
- [x] receipt_lint.py: --duplicates reporting duplicate normalized
      claim texts and duplicate non-empty source URLs, one line
      per group; exit 2 on invalid receipt or any duplicate.
- [x] README.md with literal flag mentions matching the CLI,
      including --export-rows, --export-jsonl and --duplicates.
- [x] self_test.py: runs alone in this folder with its own temp
      fixtures covering good, bad-label, missing-source,
      missing-key, wrong decidedBy, bad JSON, help, README checks,
      --export-rows good/bad/quoting cases, --export-jsonl
      good/bad cases, and --duplicates good/no-duplicates,
      duplicate-claim, duplicate-source and invalid cases.
- [ ] Host run of python3 self_test.py; no pass claimed here.

## Current step
Add offline --duplicates: GOAL.md updated first, then
receipt_lint.py, README.md and self_test.py. Awaiting host
self-test result (written by the host to SELFTEST_OUTPUT.md).

## Untested / not confirmed
- Untested: live/network behaviour - source URLs are only checked
  for shape, never fetched, so reachability is not confirmed.
- Untested: receipt schemas beyond the documented shape (object
  with claims list of objects carrying label and, for FACT, source).
- Not confirmed: whether other receipt producers use different
  claim/source key names beyond source/source_url/url.
- Duplicate comparison is only case/whitespace normalization for
  claim text and stripping for sources; punctuation or wording
  differences still count as different claims.
- Not run here: python3 self_test.py was not run by this step, so
  no exact-output log or pass is claimed; the host run is required.
