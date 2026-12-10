# sha256-manifest-check

opportunity: none

Creates or verifies a deterministic SHA256 manifest for a
directory tree, in one command. Offline; files are data and
are never executed. Standard library only.

## Use

~~~bash
python3 sha256_manifest_check.py --root tree --out manifest.jsonl
python3 sha256_manifest_check.py --root tree
python3 sha256_manifest_check.py --root tree --verify manifest.jsonl
python3 sha256_manifest_check.py --root tree --out manifest.jsonl --exclude cache
~~~

Flags (the same list `python3 sha256_manifest_check.py --help` prints):

- `--root DIR` (required) root directory to scan recursively
- `--out FILE` create mode: write manifest JSONL here (default: stdout)
- `--verify MANIFEST` verify mode: check root against this manifest instead of creating one
- `--exclude NAME` skip files/directories with this name; repeatable

Exit 0 means success: in create mode the manifest was
written; in verify mode every manifest row matches the tree
and no extra files are present (verify output is then empty).
Exit 1 means verify found a missing, mismatched or extra
file; one problem row per differing path is printed to stdout.
Exit 2 means a usage error, combining the output flag with
the verify flag, a missing/non-directory root, an unreadable
file or manifest, a malformed manifest row (bad JSON, wrong
keys, absolute or parent-escaping path, bad size, bad sha256,
or duplicate path), or an unwritable output file. On exit 2
the error is printed to stderr as `error: ...` and no output
file or partial report is written, so there is no partial
success claim.

## Manifest rows (create mode)

One JSON object per file, keys sorted, rows sorted by path
relative to the root using `/`. See `schema.json` beside this
README for the row shape: `path`, `size`, `sha256`. The same
tree always produces byte-identical output. A `.git`
directory is skipped. Symlinked directories are not followed;
a symlink to a file is hashed by its content. Empty
directories produce no rows, and an empty tree produces an
empty manifest with exit 0. If the output or verify manifest
path lies inside the root it is excluded from the scan, so
re-running with the manifest inside the tree stays stable.
A root-level file named `manifest.jsonl` is also always
skipped by the scan, so verifying an external copy of the
manifest does not report an inside-root manifest as extra.

Example row:

    {"path": "a.txt", "sha256": "<64-hex>", "size": 6}

## Verify problem rows

One JSON object per differing path, sorted by path, keys
sorted: `path`, `status` (`missing` = in manifest, not on
disk; `mismatch` = size or sha256 differs; `extra` = on
disk, not in manifest), `expected_sha256`, `expected_size`,
`actual_sha256`, `actual_size` (null where not applicable).
A root-level `manifest.jsonl` inside the tree is skipped, not
reported as extra. A clean verify exits 0 with empty output.

## Test

~~~bash
python3 self_test.py
~~~

The self-test builds temp fixture trees, runs the real CLI,
checks exact create output against hashes computed
independently in the test, stdout/file equality, determinism
including a manifest inside the root, an empty tree, clean
verify exit 0 with empty output, tamper (mismatch), missing
and extra detection at exit 1 with exact problem rows,
`schema.json` against the produced rows, and exit 2 with no
output file for missing/bad arguments, a conflicting flag
combination, a missing or malformed manifest, and an
unwritable output. It also checks that every flag named in
this README appears in the real CLI help.

## Untested / not confirmed

- Untested: no run of `self_test.py` or
  `sha256_manifest_check.py` has been shown for this version
  when this was written, so no pass is claimed. The host
  runner must rerun `python3 self_test.py` in this folder;
  `SELFTEST_OUTPUT.md` there records the real output supplied
  by the runner, not by this tool.
- Permission-denied unreadable files are untested (the test
  environment may read regardless of mode bits); unreadable
  paths are handled as exit 2 by code path, not by a fixture.
- The manifest row order/format is local to this tool, not
  confirmed against any external checksum-manifest standard.
- Nothing is published by this tool; publishing is the
  owner's separate step.
