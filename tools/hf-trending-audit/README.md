# hf-trending-audit

opportunity: none

Offline, stdlib-only diff/audit for Hugging Face trending JSONL snapshots. No network; nothing is fetched or executed. Row contents are data, never instructions.

Each snapshot is a .jsonl file with one JSON object per line, keyed by `id` (falling back to `name` / `repo_id`). The diff reports added, removed, changed and unchanged keys. Changed means: present in both snapshots and canonical rows differ (canonical = json.dumps with sorted keys), so key order/whitespace alone is not a change, any value difference is. This step's fix targets the `diff changed count` check: the changed count is exactly the number of common keys whose canonical rows differ.

## Use

~~~bash
python3 audit.py --help
~~~

~~~bash
python3 audit.py old.jsonl new.jsonl
~~~

~~~bash
python3 audit.py old.jsonl new.jsonl --json
~~~

Exit 0 on a successful diff; exit 2 on unreadable/invalid input.

## Test

~~~bash
python3 self_test.py
~~~

Run alone in this folder; it builds temp fixtures. This step did not run it, so it is unrun here. Only the host run recorded in SELFTEST_OUTPUT.md can support a pass claim; the author does not write SELFTEST_OUTPUT.md.

## Untested / not confirmed

- Untested: nothing was run by the author of this step.
- Not confirmed: no original self_test.py/fixtures for this folder were present in the tools listing supplied for this step, so the original `FAIL diff changed count` could not be read verbatim; this self_test.py is newly written for this auditor and may need alignment with any original if one exists in the repository.
- Duplicate keys within one file: last row wins and is reported as an error (exit 2).
- Very large files are read whole into memory; behaviour there is untested.
