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

Run alone in this folder; it builds temp fixtures and imports this folder's checker.py.

Host result (recorded by HivemindOS, not by this step): state passed, ran 2026-12-17 07:07 UTC, run https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49997841854. The recorded tail output was:

~~~
ok   json report
ok   json clean
ok   txt list vs doc drift exit2
ok   txt list identical exit0
ok   bad json exit2
ok   non-openapi exit2
ok   missing file exit2
SELF-TEST PASSED
~~~

SELFTEST_OUTPUT.md is written by the host from a real run; this step did not run the test and did not write that file, and the tail above is not a complete log.

## ARTIFACTS entry (embedded; 4-file limit for this commit)

- Tool: openapi-drift-check — offline operationId drift checker.
- Files: GOAL.md, checker.py, self_test.py, README.md.
- Self-test: host run passed 2026-12-17 07:07 UTC, https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49997841854 (tail output ends SELF-TEST PASSED).
- Still unconfirmed: real OpenAPI documents were not supplied.

## Untested / not confirmed

- Not confirmed: real OpenAPI files and the live schema were not available; only the `paths`/`operationId` shape and simple id lists are handled.
- $ref resolution, webhooks operationIds, and non-OpenAPI dialects are not followed.
- Very large files are read whole into memory; behaviour there is untested.
- This step itself did not execute self_test.py; the pass claim above rests only on the host-recorded run.
