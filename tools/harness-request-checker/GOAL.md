# Goal - harness-request-checker (opp-411-81)

## Checkable goal
Offline, stdlib-only checker for a harness evaluation request
(ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/55).
It reads a local JSON request (positional FILE or --input) and emits:
- a go/no-go metadata report (GO only when every required field
  is present and every URL field is URL-shaped),
- with --json, the same verdict as a JSON object,
- with --export-rows, leaderboard-ready JSONL rows, one per field
  (field, value, required, status).
Required fields (synonyms accepted): name/title, repo_url/repo/url/
github, description, license/license_url, task/task_type,
dataset/dataset_url, metric/evaluation_metric, contact/author/owner.
Exits 0 only on GO; exits 2 on NO-GO, unreadable input, bad JSON,
or a non-object request. It never fetches URLs and never submits
anything.

## Tasks
- [x] harness_request_checker.py: text GO/NO-GO report, --json,
      --export-rows leaderboard rows, --input, exit 0 / 2.
- [x] README.md with literal flag mentions matching the CLI.
- [x] self_test.py with temp fixtures (good, synonyms, missing
      field, bad URL, bad JSON, missing file).
- [ ] Host run of python3 self_test.py; no pass claimed here.

## Current step
Build opp-411-81 fresh in tools/harness-request-checker/:
GOAL.md first, then the checker, README.md and self_test.py.
Awaiting host self-test result (SELFTEST_OUTPUT.md).

## Untested / not confirmed
- Untested: live Hugging Face behaviour, leaderboard acceptance,
  and the exact field names of a live Discussion 55 request;
  reachability/truth of URLs is not confirmed (shape only).
- Untested: request schemas beyond the documented synonyms.
- Not run here: python3 self_test.py was not run by this step,
  so no exact-output log or pass is claimed; the host run is required.
