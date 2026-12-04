# hive-receipt-validator — make_submission

Stdlib-only, no-network helper that copies a local agent repo's metadata (name, URL, entry command, version) into a submission JSON in the format expected by the leaderboard ask at https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/29 . Metadata files are data, never executed; nothing is posted or uploaded.

## Files (this step)

- make_submission.py — CLI builder. Reads agent.json, metadata.json, or repo.json from a local repo directory (first found), or explicit flags. Writes submission JSON with exactly the leaderboard fields. Exit 0 written, 1 invalid metadata, 2 unreadable/bad JSON/usage.
- submission.json — concrete generated submission for this repo/tool (see section below). Committed generated output; regenerate it with make_submission.py, do not hand-edit keys.
- SUBMISSION.md — copy-paste-ready forum post for discussion 29 built from submission.json's 4 fields, with posting steps and untested limits. Documentation only; it posts nothing.
- self_test.py — standalone self-test: imports make_submission.py, checks exact output keys, dict/file/CLI paths and exit codes 0/1/2 in a temp dir, validates sample_submission.json and submission.json when present (exact values and CLI-regeneration match for submission.json), and checks SUBMISSION.md against submission.json when present.
- sample_submission.json — generic example output.
- README.md — this file.

Note: other files already in this folder (validate.py, receipt_schema.json, sample_receipts.json) are left untouched by this step.

## SUBMISSION.md — forum post

SUBMISSION.md in this folder documents the exact post to paste at https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/29 : the 4 fields from submission.json (name, url, entry_command, version) as a plain list and as a JSON block, numbered posting steps for the owner, and untested limits. It is not a posting tool. self_test.py asserts, when both files are present, that SUBMISSION.md contains the discussion URL and the exact name/url/entry_command/version values from submission.json.

## Generated submission.json

submission.json in this folder is the concrete output of make_submission.py for this tool, generated with:

~~~bash
cd tools/hive-receipt-validator
python3 make_submission.py . --name hive-receipt-validator --url https://github.com/HivemindOS-Agents/hivepunk-411/tree/main/tools/hive-receipt-validator --entry-command "python3 validate.py sample_receipts.json" --version 0.1.0 --output submission.json
~~~

Its exact contents are:

~~~json
{
  "name": "hive-receipt-validator",
  "url": "https://github.com/HivemindOS-Agents/hivepunk-411/tree/main/tools/hive-receipt-validator",
  "entry_command": "python3 validate.py sample_receipts.json",
  "version": "0.1.0"
}
~~~

self_test.py asserts this file, when present, has exactly the keys name/url/entry_command/version in order, exactly these values, validates clean, and is byte-equivalent in content to a fresh CLI regeneration with the same flags. Regenerate it with the command above whenever name/url/entry_command/version change.

## Input metadata

A JSON object in agent.json / metadata.json / repo.json, e.g.:

~~~json
{
  "name": "hivepunk-411",
  "repo_url": "https://github.com/HivemindOS-Agents/hivepunk-411",
  "entry_command": "python3 tools/hive-receipt-validator/validate.py",
  "version": "1.0.0"
}
~~~

Accepted input key aliases (read-only; never written): name/agent_name/id; url/repo_url/repository/repository_url/repo; entry_command/command/entry/run_command/launch_command; version/agent_version. Flags --name, --url, --entry-command, --version override file values.

## Output submission JSON — exact format

Exactly these 4 fields, in this order, and no others (no repo_url/command aliases):

~~~json
{
  "name": "hivepunk-411",
  "url": "https://github.com/HivemindOS-Agents/hivepunk-411",
  "entry_command": "python3 tools/hive-receipt-validator/validate.py",
  "version": "1.0.0"
}
~~~

Validation: name required and alphanumeric/._-; url required http(s); entry_command required non-empty; version required semver-like (1.2.3 or v1.2.3).

## Usage

~~~bash
cd tools/hive-receipt-validator
python3 make_submission.py /path/to/local/agent-repo --output submission.json
python3 make_submission.py . --name my-agent --url https://github.com/example/my-agent --entry-command "python3 run.py" --version 1.0.0 --output submission.json
python3 self_test.py
~~~

Default repo_dir is this folder; default output is submission.json beside the tool.

## Test command

Exact test command: `cd tools/hive-receipt-validator && python3 self_test.py`

This step could not run that command in its build environment, so no pass is claimed here. Complete output is written by the host runner to SELFTEST_OUTPUT.md in this folder; copy it from there.

## What is untested / could not be confirmed

Not run in the build environment for this step. The live discussion page could not be re-fetched/confirmed in this environment, so the exact 4-field alignment (name, url, entry_command, version) follows the ask's stated fields; re-check field names against the live discussion before submitting. Also untested: submitting/posting anything (by design, this tool only writes a local file; SUBMISSION.md documents the owner's manual posting steps), and repos whose metadata uses keys outside the alias lists above.
