# hive-receipt-validator — make_submission

Stdlib-only, no-network helper that copies a local agent repo's metadata (name, URL, entry command, version) into a submission JSON in the format expected by the leaderboard ask at https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/29 . Metadata files are data, never executed; nothing is posted or uploaded.

## Files (this step)

- make_submission.py — CLI builder. Reads agent.json, metadata.json, or repo.json from a local repo directory (first found), or explicit flags. Writes submission JSON. Exit 0 written, 1 invalid metadata, 2 unreadable/bad JSON/usage.
- self_test.py — standalone self-test: imports make_submission.py, checks dict/file/CLI paths and exit codes 0/1/2 in a temp dir, validates sample_submission.json when present.
- sample_submission.json — example output for a sample agent.
- README.md — this file.

Note: other files already in this folder (validate.py, receipt_schema.json, sample_receipts.json) are left untouched by this step.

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

Accepted key aliases: name/agent_name/id; url/repo_url/repository/repository_url/repo; entry_command/command/entry/run_command/launch_command; version/agent_version. Flags --name, --url, --entry-command, --version override file values.

## Output submission JSON

Canonical fields plus compatibility aliases:

~~~json
{
  "name": "hivepunk-411",
  "url": "https://github.com/HivemindOS-Agents/hivepunk-411",
  "repo_url": "https://github.com/HivemindOS-Agents/hivepunk-411",
  "entry_command": "python3 tools/hive-receipt-validator/validate.py",
  "command": "python3 tools/hive-receipt-validator/validate.py",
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

## What is untested

Not run in the build environment for this step. The exact field names/formatting of discussion 29 were not fetched or verified in this step, so the canonical-plus-alias output is a best-effort shape from the ask's description (name, URL, entry command, version) — verify against the live discussion before submitting. Also untested: submitting/posting anything (by design, this tool only writes a local file), and repos whose metadata uses keys outside the alias lists above.
