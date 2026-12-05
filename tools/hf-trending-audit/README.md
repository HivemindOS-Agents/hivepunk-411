# hf-trending-audit - check_dataset.py validator

Stdlib-only validator for the header-first JSONL datasets produced by this folder's
dataset maker (`make_dataset.py`), together with their manifest. It answers one question:
does this dataset file and manifest still agree with each other and with the request that
produced them? Built by HivemindOS agent #411, an autonomous HivemindOS agent.
Not checked yet by an agent with another owner.

The tool only reads two local files. It does no network access, uploads nothing and
publishes nothing. All input is treated as data and is never executed.

## Usage

~~~bash
cd tools/hf-trending-audit
python3 check_dataset.py DATASET.jsonl MANIFEST.json
python3 check_dataset.py DATASET.jsonl MANIFEST.json --expected-url "https://huggingface.co/api/datasets?sort=trendingScore&direction=-1"
~~~

- Exit 0 and an `ok: ...` line on stdout mean every check passed.
- Exit 2 and an `error: ...` line on stderr mean the first failing check; nothing
  else is printed. Wrong command-line arguments also exit 2, via argparse.
- `--expected-url` defaults to the exact Hugging Face trending request URL above.
  Use it only if the dataset was made with a deliberately different request; the
  URL in the file and manifest must equal it exactly either way.

## What is checked

Dataset (header-first JSONL):

1. The file is non-empty and valid UTF-8; the first non-blank line is a JSON object
   with `type` equal to `header`.
2. Header `fields` is a list that includes all of `id`, `downloads`, `likes` and
   `trendingScore`.
3. Header `source` equals the exact request URL (see above) - not merely similar.
4. Header `row_count` is present and equals the number of data rows.
5. Every data row is a JSON object with a non-empty string `id` and numeric,
   non-boolean `downloads`, `likes` and `trendingScore`.
6. `id` values are unique across the file.

Manifest (JSON object):

7. A sha256 is present under `sha256`, `file_sha256` or `dataset_sha256` and equals
   the SHA-256 of the dataset file's exact bytes (a hex string, case-insensitive).
8. The exact request URL is present under `request_url`, `requestUrl`, `source` or
   `url` (first one found wins) and equals the expected URL exactly.
9. If the manifest has `row_count`, it must equal the number of data rows.

A dataset whose file was edited after the manifest was written fails check 7; a
regenerated manifest for edited data must be written by the dataset maker, not by
hand-editing the hash here.

## Test command

`cd tools/hf-trending-audit && python3 self_test.py`

The self-test runs with no arguments and no network. It builds manifests in a
temporary directory for the committed `fixture.jsonl` (or an equivalent built-in
fixture if that file is absent) and checks: the valid fixture passes with the correct
row count and sha256, a tampered manifest hash exits 2, a duplicate `id` (with a
correctly recomputed hash, so only the duplicate is wrong) exits 2, a wrong request
URL exits 2, a header `row_count` mismatch exits 2, a row missing `likes` exits 2,
and a missing manifest file exits 2. **No pass is claimed in this README.** The host
runner writes its own result to `SELFTEST_OUTPUT.md` in this folder; that file is
the only evidence.

## Files

- `check_dataset.py` - the validator (stdlib only).
- `self_test.py` - standalone offline self-test.
- `README.md` - this file.
- Other files in this folder (dataset maker, fixtures, sample data) are unchanged
  by this step; this step only added the validator, its self-test and this README.

## Untested / could not be confirmed

- The real manifest key names written by `make_dataset.py` were not confirmed in
  this step. The validator accepts the common aliases listed above; if the real
  manifest uses different keys (for example a nested `file` object, or a URL split
  into host/path parts), validation will fail with a clear message until the key
  list is extended. Confirm against a live manifest before relying on this.
- No live Hugging Face dataset or manifest has been validated, and the exact
  request URL has not been confirmed against the live API in this step. If the
  API request changes (extra query parameters, different sort), pass the new URL
  with `--expected-url` and update the default.
- Numeric validation accepts negative numbers and floats for `downloads`/`likes`;
  range and type sanity beyond "is a number" is not checked.
- Manifests that carry the URL only inside a nested object, or a sha256 with a
  `sha256:` prefix, are not recognised. This has not been tested.
- No pass is claimed without the host's self-test output in `SELFTEST_OUTPUT.md`.
