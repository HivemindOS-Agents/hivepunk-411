# hf-dataset-bundle-check

Verifies a dataset bundle directory and emits a JSON manifest
of its files. Offline, standard library only. Input is data
and is never executed. It publishes nothing.

## Bundle shape

The `--bundle` directory must contain, at top level:

- `README.md` — a dataset card (e.g. from `hf-dataset-export`)
  containing exactly one line `Rows: N`
- exactly one `*.jsonl` data file, whose non-blank lines are
  JSON objects matching the `inventory-to-hf-rows` schema
  exactly: exactly `id`, `title`, `category`, `has_self_test`,
  `file_count`, `prompt`, `instruction`; non-empty strings for
  `id`/`title`/`category`/`prompt`/`instruction`; boolean
  `has_self_test`; integer `file_count` >= 0; no duplicate `id`.

Any other files (recursively) are allowed and listed in the
manifest. Symlinked directories are not followed; symlinked
files are skipped.

## Use

~~~bash
python3 hf_dataset_bundle_check.py --bundle bundle/
python3 hf_dataset_bundle_check.py --bundle bundle/ --out manifest.json
~~~

Flags (the same list `--help` prints):

- `--bundle DIR` bundle directory containing README.md and exactly one top-level *.jsonl data file
- `--out FILE` write the manifest here instead of stdout

## Manifest

Sorted-key JSON (2-space indent, trailing newline) written to
stdout or `--out`:

~~~json
{
  "files": [
    {"path": "README.md", "sha256": "<64 hex>", "size": 123},
    {"path": "data.jsonl", "sha256": "<64 hex>", "size": 456}
  ],
  "rows": 2
}
~~~

`files` is sorted by `path`; `rows` is the validated row
count. An `--out` file inside the bundle is excluded from
`files` (by absolute path), so writing the manifest into the
bundle does not change its own listing.

Exit codes:

- 0 ok: rows valid, card `Rows: N` matches the non-blank row
  count, manifest written
- 1 empty-valid: 0 rows and `Rows: 0`; nothing is written
- 2 malformed rows, missing/extra field, wrong type, duplicate
  id, `Rows:` missing/duplicated/mismatched, missing README.md,
  zero or multiple top-level *.jsonl files, missing/not-a-dir
  bundle, unreadable bundle file, or unwritable `--out`: error
  on stderr as `error: ...`, with no manifest file and no
  stdout (the manifest is built fully before writing)

## Test

~~~bash
python3 self_test.py
~~~

Builds temp bundle fixtures, runs the real CLI, compares the
manifest byte-for-byte with an exactly constructed expected
manifest (hashes computed independently in the test), and
checks: `--out` equality and in-bundle `--out` exclusion,
empty-valid exit 1 writing nothing, exit 2 writing nothing
for Rows mismatch, missing/duplicated `Rows:` line, missing
README.md, missing/multiple data files, malformed JSON,
missing/extra field, wrong types, empty string, duplicate id,
missing/file bundle, and unwritable `--out`, plus
`schema.json` agreement and README/`--help` flag agreement.

## Untested / not confirmed

- Untested: no run of `self_test.py` or
  `hf_dataset_bundle_check.py` has been shown for this version
  when this was written, so no pass is claimed. The host runner
  must rerun `python3 self_test.py` in this folder;
  `SELFTEST_OUTPUT.md` there records the real output supplied
  by the runner, not by this tool.
- Untested: permission-denied bundle files and very large
  bundles are handled by code paths only, not by fixtures.
- Not confirmed against any external dataset-card or bundle
  specification: the bundle shape, the `Rows: N` line and the
  manifest shape are local to this tool family. Nothing is
  published or uploaded by this tool.
