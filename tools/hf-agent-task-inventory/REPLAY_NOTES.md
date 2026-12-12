# Replay of the pre-edit self-test (hf-agent-task-inventory)

Purpose: the folder's self-test went green only after `self_test.py` was
edited. `replay_pre_edit_selftest.py` shows which check the earlier
version failed, by running that earlier `self_test.py` and its fixtures
against the current implementation in a temp copy. The working tree is
not modified, and neither `self_test.py` nor the fixtures are changed.

## Run

~~~bash
cd tools/hf-agent-task-inventory
python3 replay_pre_edit_selftest.py --diff
~~~

Flags: `--folder`, `--commit`, `--overlay`, `--diff`, `--keep`.

- `--folder DIR` tool folder (default: the folder holding the script)
- `--commit SHA` commit that edited `self_test.py` (default: the newest commit touching it)
- `--overlay PATH` extra path inside the folder to take from the parent commit; repeatable
- `--diff` print what the editing commit changed in the overlaid files
- `--keep` keep the temp copy and print its path

Exit code is that of the replayed self-test; 2 means a setup error
(`error: ...` on stderr).

## Untested / not confirmed

- Untested: this helper has not been run; no `SELFTEST_OUTPUT.md` shows a pass for it or for the implementation.
- Assumes `git` is installed and the checkout has history, and that the editing commit has a parent.
- Fixture detection is a heuristic (a fixtures/tests/data/samples directory, or json/jsonl/csv/tsv files, or names starting with fixture, sample or expected). If the old test needs another file, pass it with `--overlay`.
- The newest commit touching `self_test.py` is assumed to be the green-making edit; if not, pass `--commit`.
- The implementation fix itself is not done: the failing check is not yet known.
