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

Runs alone in this folder on temp fixtures. The author did not run it; only the host run recorded in SELFTEST_OUTPUT.md can support a pass claim.

## Untested / not confirmed

- Not run by the author of this step.
- The real submission schema is unconfirmed; fields are assumed.
- Very large files are read whole into memory.
