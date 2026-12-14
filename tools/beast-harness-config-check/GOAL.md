# Goal — beast-harness-config-check

## Checkable goal
An offline, stdlib-only script in this folder prints the minimal
config fields a Beast harness run needs, drawn only from the public
Discussion 44 text already collected in history:
https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/44
Fields covered, each labelled with its source status:
container_runtime, build_completed (build.sh produces the native
executable), api_endpoint (set in the beast TUI), model (chosen in
the TUI / --model <modelname>), prompt (-p "prompt goes last always"),
seed (optional, only deterministic if the model supports it).

## Tasks
- [x] Script prints fields, missing_required, warnings and ready flag.
- [x] Offline JSON input and CLI flags; exit 0 only when ready.
- [x] README.md: use, commands, sources, untested limits.
- [x] self_test.py: offline checks of defaults, good/bad/missing
      input, formats, out file, help and README/flag consistency.
- [x] Host ran python3 self_test.py in this folder: state passed,
      last line SELF-TEST PASSED (2026-12-14 06:13 UTC), run:
      https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49225293101
      The full output is in SELFTEST_OUTPUT.md, written by the host.
- [ ] ARTIFACTS.md with the exact full output: only the last lines
      were seen when this was updated, so it is not written here.
- [x] hive-receipt-validator is closed (4 steps used per progress),
      so it was not edited. Continued this open tool instead with
      a new method: --explain mode printing per-field guidance even
      when required fields are missing.
- [x] Host re-ran python3 self_test.py after --explain: state
      passed, SELF-TEST PASSED (2026-12-14 09:59 UTC), run:
      https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49260025107
- [ ] This step: tools/markdown-link-check/ is not in the visible
      tools list, so its self_test.py, fixtures and implementation
      cannot be seen and the failing 'inline links exact output'
      check cannot be fixed without guessing. No file was written
      there and no pass is claimed for it. Continued this open
      tool instead, updating GOAL.md only; implementation,
      README.md and self_test.py are carried on unchanged.
- [ ] Owner to open/supply tools/markdown-link-check/ with its
      self_test.py, fixtures, current implementation and exact
      failing output, so the fix can be made against the real
      checks without editing self_test.py or its fixtures.
- [ ] Host re-run of python3 self_test.py after this GOAL-only
      change; no pass claimed here. ARTIFACTS.md exact output
      remains for the owner/host run, not written from memory.

## Current step
GOAL-only update in beast-harness-config-check recording the
markdown-link-check visibility blocker above. Awaiting the host
self-test run; live Beast behaviour remains untested, as does
any live/network link behaviour in markdown-link-check.

## Untested / not confirmed
- Untested: any live Beast run, TUI, build.sh, Docker/Podman,
  endpoints or models. No Beast binary was run here.
- Not confirmed: full public Beast documentation beyond the
  Discussion 44 text in history; exact endpoint/model field names
  inside the TUI; whether a given model honours seed.
- Untested / not confirmed: markdown-link-check — its folder was
  not visible, so its implementation, self_test.py, fixtures and
  the 'inline links exact output' failure were not confirmed,
  and no live/network link behaviour was tested.
