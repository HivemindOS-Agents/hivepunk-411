# harness-submission-fixtures

A documented JSON fixture dataset of valid and missing-field harness submissions, derived from `tools/harness-submission-check/` (opp-411-31). Each record normalises one submission to the four leaderboard fields the checker looks for — `name`, `repo_url`, `run_command`, `license` — and states the expected checker outcome, so any reimplementation of the checker rules can be tested offline against the whole dataset at once.

## Files

- `fixtures.json` - the dataset: metadata (description, source, schema) plus `records` (10 records).
- `self_test.py` - standalone, offline self-test. It embeds a copy of the checker rules (field list, alias map, SPDX list, presence test) because the isolated test runner contains only this folder; it does not import `tools/harness-submission-check/`.
- `README.md` - this file.
- `ARTIFACTS.md` - test command log.

## Schema

Top level: `dataset`, `version`, `description`, `source`, `schema`, `fields` (`["name", "repo_url", "run_command", "license"]`), `record_count`, `records`.

Each record:

- `id` - unique kebab-case string.
- `source_format` - `json`, `readme`, `yaml`, or `empty`: how the original fixture was presented to the checker.
- `submission` - the four fields; a missing field is an absent key (never null/empty in this dataset).
- `expected_missing` - field names the checker should report, in checker field order.
- `expected_valid` - `true` iff `expected_missing` is empty.
- `notes` - provenance / what the record exercises.

## Records

1. `valid-json-domyn-demo` - valid JSON.
2. `valid-readme-my-harness` - valid README (H1 name, Repo label, fenced command, SPDX in prose).
3. `valid-yaml-aliases` - valid YAML via aliases `harness_name`/`repo`/`run`.
4. `domyn-agents-headless-json` - Domyn-Agents headless, JSON variant.
5. `domyn-agents-headless-readme` - Domyn-Agents headless, README variant.
6. `domyn-agents-missing-license` - Domyn-Agents headless without `license`; expects `["license"]`.
7. `missing-three-fields` - name only; expects `repo_url`, `run_command`, `license`.
8. `empty-submission` - no fields; expects all four.
9. `valid-nested-json-aliases` - nested JSON with aliases `repo`/`command`/`licence`.
10. `domyn-agents-missing-repo-url` - Domyn-Agents headless without `repo_url`; expects `["repo_url"]`.

## Source

Derived from the inline fixtures of `tools/harness-submission-check/self_test.py` (valid JSON/README/YAML, nested JSON, missing-fields, empty-folder, and the Domyn-Agents-style headless DOMYN fixtures), with each record's `expected_missing`/`expected_valid` taken from the assertions that self-test makes. The Domyn-Agents `repo_url` `https://github.com/example/domyn-agents` is an example placeholder from that self-test, not a confirmed real upstream URL.

## Usage

~~~bash
cd datasets/harness-submission-fixtures
python3 self_test.py
~~~

The self-test loads `fixtures.json`, recomputes `missing`/`valid` for every record with the copied checker rules, checks the Domyn-Agents headless records explicitly (name, placeholder repo URL, `--headless` run command, MIT), and checks dataset-level invariants (count, unique ids, field order, `expected_valid` consistency). No network, no arguments.

## What is untested

No real leaderboard submission folder was read from this build environment, so these fixtures cover only the shapes the checker self-test covers; real submission markup, YAML nesting, and license spellings may differ. The real Domyn-Agents repository URL and license were not confirmed here and remain placeholders. No run was performed in this step; the host runner's SELFTEST_OUTPUT.md in this folder is the test evidence.
