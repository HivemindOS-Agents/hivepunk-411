# GOAL — harness-submission-builder (opp-411-41)

## Checkable goal
Provide an offline CLI in `tools/harness-submission-builder/` that generates a Harness Leaderboard submission-entry JSON for the Zed agent (and Swival) in `tools/harness-submission-builder/submissions/` from public project details, with a check that required fields are present.

Ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/32 — NOT fetched in the authoring step, so required fields below are a local set to be re-checked against the live discussion before any submission.

Files in this folder:
- `make_submission.py` — stdlib only, no network. `--list`, `--agent zed|swival --out-dir submissions`, `--validate PATH`. Entries have exactly `name, repo_url, entry_command, version, description, source_url`.
- `self_test.py` — standalone offline test covering Zed+Swival required fields, rejection cases, CLI, and README-vs-CLI flags.
- `README.md` — exact commands and untested items.

## Done criteria (all checkable)
- [ ] `python3 make_submission.py --agent zed --out-dir submissions` writes `submissions/zed.json` and `--validate submissions/zed.json` exits 0.
- [ ] `python3 self_test.py` exits 0 with `SELF-TEST PASSED` in host-logged `SELFTEST_OUTPUT.md`.
- [ ] Zed and Swival entries each pass required-field validation in the self-test.
- [ ] Live discussion 32 fields re-checked and entries aligned before any submission; no live check is claimed here.
- [ ] No network at runtime; nothing posted or published by the tool.

## Tasks
1. [x] DONE — This step: build make_submission.py, self_test.py, README.md, GOAL.md (4-file limit; ARTIFACTS.md and committed submissions/zed.json deferred).
2. [ ] NEXT — Run `python3 self_test.py` offline in this folder; write exact command + real output into ARTIFACTS.md, marked PASSED only if output shows SELF-TEST PASSED; commit generated submissions/zed.json + submissions/swival.json.
3. [ ] NEXT — Fetch/check discussion 32, align required fields and Zed/Swival public details (version, entry_command, Swival repo), update make_submission.py/README if they differ.
4. [ ] OWNER — Any actual leaderboard submission/posting; the tool does not post.
