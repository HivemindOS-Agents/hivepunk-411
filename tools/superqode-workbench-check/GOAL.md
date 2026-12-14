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
- [ ] Host re-run of python3 self_test.py after this change;
      no pass claimed here without that output.

## Current step
This step: beast-harness-config-check is closed per progress,
so that folder was not changed. Extended this open tool with
--export-rows instead.

## Untested / not confirmed
- Untested: live SuperQode, any live repo/license URL fetch,
  leaderboard acceptance, and live Beast/TUI behaviour.
- Reachability is reported unchecked offline.
