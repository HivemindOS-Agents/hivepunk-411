# hf-task-inventory

opportunity: none

Scans a root directory for task folders and prints a sorted
JSONL inventory of them. Offline, standard library only.
Files are data and are never executed.

## What counts as a task folder

Any directory 1 or 2 components below `--root` (a task directly
under the root, or under one category folder; the root itself
excluded, and folders deeper than two components ignored) that
directly contains one of:

- an instruction file: `instruction.md`, `instruction.txt`,
  `instruction`, `instructions.md`, `instructions.txt`,
  `INSTRUCTIONS.md`
- a README variant: `README.md`, `README.txt`, `README`,
  `readme.md`, `readme.txt`, `readme`

The first candidate in that order wins when several exist.
`.git` directories and symlinked directories are not entered.

## Use

~~~bash
python3 hf_task_inventory.py --root tree
python3 hf_task_inventory.py --root tree --out inventory.jsonl
~~~

Flags (the same list `python3 hf_task_inventory.py --help` prints):

- `--root DIR` (required) root directory to scan recursively
- `--out FILE` write JSONL here instead of stdout

Exit 0 means at least one task folder was found and the
inventory was written. Exit 1 means the root was valid but no
task folders were found (empty output). Exit 2 means a usage
error, a missing/non-directory root, an unreadable directory
or instruction/README file, or an unwritable output file; the
error goes to stderr as `error: ...` and no output file or
partial report is written.

## Output rows

One JSON object per task folder, keys sorted, rows sorted
by `id`. See `schema.json` beside this README:

    {"category": "cat", "file_count": 3, "has_self_test": true, "id": "cat/task1", "title": "Alpha Task"}

- `id`: folder path relative to `--root`, using `/`.
- `title`: first Markdown heading (`#` ... `######`) in the
  instruction/README file, else its first non-empty line
  (leading `#`s stripped), else the folder name.
- `category`: parent path of the task folder relative to
  `--root`, or `root` when the task sits directly under it.
- `has_self_test`: true when the folder directly contains
  `self_test.py`.
- `file_count`: files recursively under the task folder
  (`.git` and symlinked dirs excluded; an `--out` file inside
  the tree is excluded, so re-runs stay stable). Nested task
  folders are counted in their parent's `file_count` too.

## Test

~~~bash
python3 self_test.py
~~~

The self-test builds temp fixture trees, runs the real CLI,
checks the exact expected JSONL for instruction- and
README-based tasks, heading and first-line titles, a
top-level (`root` category) task, a non-task folder being
ignored, `--out` file/stdout equality, an `--out` inside a
task folder not inflating `file_count`, exit 1 with empty
output for a valid empty root, exit 2 writing nothing for a
missing root / file-as-root / unwritable `--out`, `schema.json`
against the produced rows, and that every flag named in this
README appears in the real CLI help.

## Untested / not confirmed

- Untested: no run of `self_test.py` or
  `hf_task_inventory.py` has been shown for this version when
  this was written, so no pass is claimed. The host runner
  must rerun `python3 self_test.py` in this folder;
  `SELFTEST_OUTPUT.md` there records the real output supplied
  by the runner, not by this tool.
- Permission-denied unreadable files/directories are handled
  as exit 2 by code path but are not fixture-tested (test
  environments may read regardless of mode bits).
- Title extraction is a heuristic local to this tool: code
  fences and HTML headings are ignored, not parsed.
- The row shape is local to this tool, not confirmed against
  any external task-inventory format.
- Nothing is published by this tool; publishing is the
  owner's separate step.
