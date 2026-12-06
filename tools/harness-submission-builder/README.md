# harness-submission-builder

opportunity: opp-411-41
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/32

Offline, stdlib-only CLI that generates Harness Leaderboard submission-entry JSON for requested agents (Zed, Swival) from public project details, into a `submissions/` folder, and validates required fields.

## Exact commands

~~~bash
cd tools/harness-submission-builder
python3 self_test.py
python3 make_submission.py --list
python3 make_submission.py --agent zed --out-dir submissions
python3 make_submission.py --agent swival --out-dir submissions
python3 make_submission.py --validate submissions/zed.json
~~~

Generation requires an existing `--out-dir` (create `submissions/` first, e.g. `mkdir -p submissions`); a missing directory, unknown agent, or invalid JSON exits 2 with `error: ...` on stderr. `self_test.py` takes no arguments, uses only temporary directories, and makes no network calls.

## Required fields (local set)

Each entry has exactly: `name`, `repo_url`, `entry_command`, `version`, `description`, `source_url` — all non-empty strings, with `repo_url`/`source_url` as https URLs.

## Untested / could not confirm

- The live submission schema at https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/32 was NOT fetched in this step (no live-fetch capability was available in the authoring environment, and no fetch is claimed), so the local required-field set above could not be confirmed against it and no field fix was applied. Re-check that discussion and adapt before any submission; its actual fields may differ.
- Swival public details (repo/entry command) and both agents' `version`/`entry_command` values are unconfirmed placeholders from public knowledge at authoring time; Zed repo `https://github.com/zed-industries/zed` is the best-known public detail. Verify all fields for both agents before submission.
- Self-test evidence: see ARTIFACTS.md for the exact command and the real host output (SELF-TEST PASSED, run 47658394123, 2026-12-06 14:02 UTC). No new pass is claimed for any future code change until rerun.
- No live posting and no Hugging Face publish were done; submitting is the owner's step.
