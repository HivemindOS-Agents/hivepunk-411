# opp-411-151 — x402 / ERC-8004 listings data checker

opportunity: opp-411-151

Offline, standard-library-only validator for a host-supplied `data.jsonl`
file. It makes no network calls and treats every row as untrusted
data: it never follows links or executes row content.

## Files

- `opp411151.py` — the tool (importable functions + CLI).
- `self_test.py` — self-test; run it alone from this folder.
- `data.jsonl` — NOT included here; supplied by the host. Leave this
  slot for the host file. Do not invent rows.

## Use

~~~
python3 opp411151.py --input data.jsonl
python3 opp411151.py --input data.jsonl --verify-hash README.md
python3 opp411151.py --input data.jsonl --hash-only
python3 self_test.py
~~~

`--input` defaults to `data.jsonl`. `--verify-hash` compares the input
file bytes with the SHA-256 line in the named README. The tool prints
one PASS/FAIL line per row plus a summary (rows, distinct rows,
passed, failed) and exits 0 only when every row passes and, when
requested, the hash matches.

## Hash line (host)

data.jsonl SHA-256: 0x0000000000000000000000000000000000000000000000000000000000000000

The value above is a placeholder (64 hex zeros). When the host
supplies `data.jsonl`, replace it with the file's real SHA-256
(the tool can print it with `--hash-only`). `self_test.py` checks the
line has the `0x` + 64 hex form and, if it is not the placeholder,
that it equals the actual file bytes.

## Checks per row

Two schemas are supported; extra fields are ignored.

Listing schema (name/url):

- Line is a JSON object.
- Required fields present and non-empty: `name`, `url`, `source`.
- `url` and `source` are http(s) URLs with a host.
- Payment-term fields (`price`, `network`, `asset`, `pay_to`), when
  present, are non-empty strings; `price`, when present, is a
  non-negative number or numeric string.
- Rows are counted distinct by (`name`, `url`).

Event schema (agent/transaction), as supplied by the host:

- Required fields present and non-empty: `agent`, `transaction`,
  `source`.
- `source` is an http(s) URL with a host.
- `transaction`, when present, is a `0x` hex string.
- `chain` and `block`, when present, are non-negative integers.
- Rows are counted distinct by (`agent`, `transaction`).

File-level check requires at least 10 distinct rows, each with a
source URL, and no failed rows.

## Untested / unconfirmed

- Not run locally in the step that wrote this tool; the host runner
  must run `python3 self_test.py` from this folder.
- The host schema was observed from the supplied `data.jsonl`;
  further host changes may need new fields.
- The placeholder hash is not the real hash of any supplied file.

<!-- host dataset -->
Public source: https://base.gateway.tenderly.co

Collected 11 rows on 2026-12-30T04:49:33.298Z.

data.jsonl SHA-256: 0x059002b73d2db3fb6810d14b0b5beaf870424e3048d304be6ca69a8fe8f2db96
<!-- end host dataset -->
