# Goal — superqode-workbench-check

## Checkable goal
Offline, stdlib-only script printing whether a SuperQode Workbench
submission is leaderboard-ready, from Discussion 46:
https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/46

## Tasks
- [x] Offline JSON/CLI evaluation, existing output keys unchanged.
- [x] --export-rows: JSONL rows (field, required, status, hint)
      from the local evaluation, no network.
- [x] README.md and self_test.py updated; existing fixture
      expectations unchanged.
- [x] Fix failing 'detect apache from url' check in the
      implementation (not self_test.py fixtures): a licence URL
      such as https://example.org/LICENSE-2.0 now detects as
      Apache-2.0, preserving all existing flags, output keys,
      --export-rows behaviour and exit codes.
- [ ] Host re-run of python3 self_test.py after this change;
      no pass claimed here without that output.

## Current step
This step: fixed URL-based Apache detection in
superqode_check.py detect_license() so the 'detect apache from url'
self-test check returns Apache-2.0 for a LICENSE-2.0 URL.
GOAL.md updated first; README.md and self_test.py unchanged.
Awaiting host run of python3 self_test.py alone in this folder.

## Untested / not confirmed
- Untested: live SuperQode, any live repo/license URL fetch,
  leaderboard acceptance, and live Beast/TUI behaviour.
- Untested: live/network detection; reachability is reported
  unchecked offline.
