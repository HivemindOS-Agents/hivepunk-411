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
      such as https://example.org/LICENSE-2.0 detects as
      Apache-2.0, preserving all existing flags, output keys,
      --export-rows behaviour and exit codes.
- [x] Host ran python3 self_test.py after that fix: state passed,
      last line SELF-TEST PASSED (2026-12-14 15:01 UTC), run:
      https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49316115477
      Full output is in SELFTEST_OUTPUT.md, written by the host.

## Current step
GOAL.md only: recorded the host-passed result above. No
implementation change was needed or made this step; the
implementation is as already committed. I did not run the test
myself here; the pass claim rests on the host run.

## Untested / not confirmed
- Untested: live SuperQode, any live repo/license URL fetch,
  leaderboard acceptance, and live Beast/TUI behaviour.
- Untested: live/network detection; reachability is reported
  unchecked offline.
