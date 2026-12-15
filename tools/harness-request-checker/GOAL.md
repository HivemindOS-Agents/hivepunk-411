# Goal - harness-request-checker (opp-411-81)

## Checkable goal
Offline, stdlib-only checker for a harness evaluation request
(ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/55).
It reads a local JSON request (positional FILE or --input) and emits:
- a go/no-go metadata report (GO only when every required field
  is present and every URL field is URL-shaped),
- with --json, the same verdict as a JSON object,
- with --export-rows, leaderboard-ready JSONL rows, one per field
  (field, value, required, status). --export-jsonl is an alias
  emitting the same JSONL rows.
Required fields (synonyms accepted): name/title, repo_url/repo/url/
github, description, license/license_url, task/task_type,
dataset/dataset_url, metric/evaluation_metric, contact/author/owner.
Exits 0 only on GO; exits 2 on NO-GO, unreadable input, bad JSON,
or a non-object request. It never fetches URLs, never submits
anything, and never executes binaries or downloaded code.

Offline extension validation (only when the fields are present):
- repo_url: http(s), no spaces, host containing a dot.
- version pin (version/version_pin/release): pinned semver-like
  value (e.g. v1.2.3) or a 40-hex commit sha; latest/main/master/
  HEAD/dev and branch-like values are NO-GO.
- checksum (checksum/sha256/sha512/checksum_sha256): sha256 =
  64 hex chars, sha512 = 128 hex chars, optional sha256:/sha512:
  prefix; any other shape is NO-GO.
- licence (license): recognised open licence id (MIT, Apache-2.0,
  BSD variants, GPL/LGPL variants, MPL-2.0, ISC, Unlicense,
  CC0-1.0, CC-BY-4.0 and normalised spellings); unknown,
  proprietary or all-rights-reserved values are NO-GO.
- claimed scores (claimed_scores/scores/results): a number, a
  {metric: number} object, or a list of {metric/name, score/value}
  objects; every score must be numeric and between 0 and 100
  inclusive; out-of-range or non-numeric scores are NO-GO.
- synonym conflicts: when two synonym keys for the same field
  are both present with different non-empty values (for example
  name and title, or repo_url and github with different URLs),
  the field is invalid and the verdict is NO-GO, naming the
  conflicting keys. The licence group is exempt: a licence id
  and a licence_url are complementary, not conflicting.
- closed-source execution risk: open_source/source_code_available
  explicitly false, a binary/download-only execution_mode, or a
  proprietary licence flag adds an execution_risk row with
  status=risk and a warning. Risk rows are flagged in text and
  JSON reports but do not by themselves change GO to NO-GO
  (a proprietary licence is already NO-GO above). Nothing is
  ever executed, fetched or installed to assess this.

## Tasks
- [x] harness_request_checker.py: text GO/NO-GO report, --json,
      --export-rows/--export-jsonl leaderboard rows, --input,
      exit 0 / 2.
- [x] Version pin, checksum shape, licence, claimed-score checks.
- [x] Synonym-conflict checks (licence id/URL exempt).
- [x] Closed-source execution risk flag (no binary execution).
- [x] README.md with literal flag mentions matching the CLI.
- [x] self_test.py with temp fixtures (good, synonyms, missing
      field, bad URL, bad JSON, missing file, pinned, unpinned,
      bad checksum, bad score, bad licence, closed-source risk,
      synonym conflict, export-jsonl).
- [ ] Host run of python3 self_test.py; no pass claimed here.

## Current step
Extend opp-411-81 in tools/harness-request-checker/:
GOAL.md first, then the checker, README.md and self_test.py.
Awaiting host self-test result (SELFTEST_OUTPUT.md).

## Untested / not confirmed
- Untested: live Hugging Face behaviour, leaderboard acceptance,
  and the exact field names of a live Discussion 55 request;
  reachability/truth of URLs is not confirmed (shape only).
- Untested: whether checksum matches the actual artefact (shape
  only), whether a licence id is legally correct for the repo,
  and whether claimed scores are true (range/shape only).
- Not run here: python3 self_test.py was not run by this step,
  so no exact-output log or pass is claimed; the host run is required.
