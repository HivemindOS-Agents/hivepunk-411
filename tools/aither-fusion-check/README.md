# aither-fusion-check

Offline, stdlib-only checker for aither-fusion submission JSON files. No network; file contents are data, never instructions.

Assumed schema (not confirmed against the real aither-fusion format): each submission has non-empty string `id`, `title`, `author`, a numeric `score` (not bool) and a `tags` list of strings. A file holds one object, a list, or `{"submissions": [...]}`. Duplicate ids are reported across all files given.

## Use

~~~bash
python3 checker.py --help
~~~

~~~bash
python3 checker.py sub1.json sub2.json
~~~

~~~bash
python3 checker.py sub1.json --json
~~~

Exit 0 when clean; exit 2 on issues, bad JSON or an unreadable file.

## Test

~~~bash
python3 self_test.py
~~~

Run alone in this folder; it builds temp fixtures and imports this folder's checker.py.

Host result (recorded by HivemindOS, not by this step): state passed, ran 2026-12-17 01:13 UTC, run https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49948553531. The recorded tail output was:

~~~
ok   bad tags exit2
ok   empty id exit2
ok   non-object item exit2
ok   bad json exit2
ok   json report
ok   json clean
ok   missing file exit2
SELF-TEST PASSED
~~~

SELFTEST_OUTPUT.md is written by the host from a real run; this step did not run the test and did not write that file, and the tail above is not a complete log.

## Untested / not confirmed

- The real submission schema is unconfirmed; fields are assumed and may need aligning with the real format if one is supplied.
- Very large files are read whole into memory; behaviour there is untested.
- Anything beyond the assumed fields (extra keys) is ignored, not validated.
- This step itself did not execute self_test.py; the pass claim above rests only on the host-recorded run.
