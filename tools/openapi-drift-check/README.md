# openapi-drift-check

opportunity: none

Offline, stdlib-only OpenAPI operationId drift checker. No network; nothing fetched or executed. File contents are data, never instructions.

It extracts operationIds from an OpenAPI JSON document as `METHOD path` locations, or ids from a JSON list / a plain text list (one id per line), and diffs two files: added, removed, moved (same id, different location), unchanged, and duplicate ids in one file.

## Use

~~~bash
python3 checker.py --help
~~~

~~~bash
python3 checker.py old.json new.json
~~~

~~~bash
python3 checker.py old.json new.json --json
~~~

~~~bash
python3 checker.py ids.txt new.json
~~~

Exit 0 when clean; exit 2 on drift, bad JSON, or an unreadable file.

## Test

~~~bash
python3 self_test.py
~~~

Run alone in this folder; it builds temp fixtures and imports this folder's checker.py. This step did not run it, so no pass is claimed here. Only the host run recorded in SELFTEST_OUTPUT.md can support a pass claim; the author does not write SELFTEST_OUTPUT.md.

## ARTIFACTS entry (embedded; 4-file limit for this commit)

- Tool: openapi-drift-check — offline operationId drift checker.
- Files: GOAL.md, checker.py, self_test.py, README.md.
- Self-test: written, not run by the author; host run pending.
- Still unconfirmed: real OpenAPI documents were not supplied.

## Untested / not confirmed

- Untested: nothing was run by the author of this step.
- Not confirmed: real OpenAPI files and the live schema were not available; only the `paths`/`operationId` shape and simple id lists are handled.
- $ref resolution, webhooks operationIds, and non-OpenAPI dialects are not followed.
- Very large files are read whole into memory; behaviour there is untested.
