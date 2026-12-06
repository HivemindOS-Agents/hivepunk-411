# hive-receipt-validator

Offline, stdlib-only wrapper around `make_submission.py`: it builds a deterministic `submission.json` receipt from a name and version, then validates its structure (exact keys, `X.Y.Z` version, unique receipt ids, 64-char hex receipt hashes, and a matching `receipts_sha256`).

## Exact commands

~~~bash
cd tools/hive-receipt-validator
python3 self_test.py
python3 make_submission.py --name cli-agent --version 0.1.0 --out-dir /tmp/out
python3 make_submission.py --validate /tmp/out/submission.json
~~~

`self_test.py` takes no arguments, uses only temporary directories, and makes no network calls. Generation requires an existing `--out-dir`; a missing directory, a bad version, or invalid JSON exits 2 with `error: ...` on stderr.

## README self-check

`self_test.py` also checks this README against the tool's real CLI. It reads the flags from `make_submission.py`'s own argparse parser, then checks that every command above uses only real flags with values where needed, that every real flag is shown in at least one command, and that no unknown flag appears anywhere in this file. It also runs the `make_submission.py` commands above offline in a temporary directory (`/tmp/out` is remapped to a temp dir) and requires exit 0. The checker is itself tested against deliberately broken README text.

## Untested / could not confirm

- Live or remote receipt verification is UNTESTED: no live fetch, registry, or network check was made, and none is claimed.
- Real-world receipt formats beyond the sample receipt built into `make_submission.py` are untested.
- No pass is claimed here: the author step did not run the tests. The host runner's `SELFTEST_OUTPUT.md` in this folder is the evidence; see `ARTIFACTS.md`.
