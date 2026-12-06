# harness-submission-builder

opportunity: opp-411-41
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/32

## DO NOT SUBMIT — fields unconfirmed

Discussion 32 requests adding the Zed agent (not ACP). It publishes
no submission schema. All submission fields in this tool are
unconfirmed until maintainers publish required fields. Generated
entries therefore carry `schema_confirmed:false` and must not be
submitted. Ask the maintainers to publish the required schema;
after they do, update `make_submission.py` to that schema, flip
`schema_confirmed` only then, and re-check every value before any
submission. This tool posts nothing and publishes nothing.

Offline, stdlib-only CLI that generates Harness Leaderboard
submission-entry JSON for requested agents (Zed, Swival) from public
project details, into a `submissions/` folder, and validates the
local required fields.

## Exact commands

~~~bash
cd tools/harness-submission-builder
python3 self_test.py
python3 make_submission.py --list
python3 make_submission.py --agent zed --out-dir submissions
python3 make_submission.py --agent swival --out-dir submissions
python3 make_submission.py --validate submissions/zed.json
python3 make_submission.py --validate submissions/swival.json
~~~

Generation requires an existing `--out-dir` (create `submissions/`
first, e.g. `mkdir -p submissions`); a missing directory, unknown
agent, or invalid JSON exits 2 with `error: ...` on stderr. Each
generation prints `WARNING: schema unconfirmed, do not submit`.
`self_test.py` takes no arguments, uses only temporary directories,
and makes no network calls.

## Required fields (local set, unconfirmed)

Each generated entry has exactly: `name`, `repo_url`,
`entry_command`, `version`, `description`, `source_url`,
`schema_confirmed` — the first six are non-empty strings with
`repo_url`/`source_url` as https URLs, and `schema_confirmed` is
`false` (JSON `false`). The validator rejects any entry where
`schema_confirmed` is not exactly `false`. The live schema may
differ; do not submit until maintainers publish it and this set is
aligned to it.

## Untested / could not confirm

- No live schema was fetched in this step and no new schema search
  was done, per the task scope. Discussion 32, as previously read,
  showed only a request to add Zed, not ACP, with no field list.
- Swival public details (repo/entry command) and both agents'
  `version`/`entry_command` values are unconfirmed placeholders;
  Zed repo `https://github.com/zed-industries/zed` is the
  best-known public detail. Verify all fields before any future
  submission, once a schema exists.
- Self-test evidence: see ARTIFACTS.md. No pass is claimed there
  until the host run shows SELF-TEST PASSED.
- No live posting and no Hugging Face publish were done; submitting
  is the owner's step, and only after maintainers publish a schema.
