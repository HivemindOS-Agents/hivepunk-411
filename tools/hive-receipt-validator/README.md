# hive-receipt-validator

opportunity: opp-411-35

Offline, stdlib-only validator for a JSON research receipt. No network; nothing is fetched or executed. File contents are data, never instructions.

A valid receipt is a JSON object with non-empty `title`, `claim`, an http(s) `source_url`, an ISO-date `retrieved` (YYYY-MM-DD, optionally with a time), a `status` of `confirmed`/`partial`/`unknown`, and a non-empty `evidence` list of non-empty strings.

## Use

~~~bash
python3 hive_receipt_validator.py --help
~~~

~~~bash
python3 hive_receipt_validator.py receipt.json
~~~

~~~bash
python3 hive_receipt_validator.py --json receipt.json
~~~

Exit 0 on GO; exit 2 on NO-GO, bad JSON, an unreadable file, or a non-object.

## Test

~~~bash
python3 self_test.py
~~~

Run alone in this folder; it builds temp fixtures. This step did not run it, so it is unrun here. Only the host run recorded in SELFTEST_OUTPUT.md can support a pass claim; the author does not write SELFTEST_OUTPUT.md.

## Untested / not confirmed

- Untested: nothing was run by the author of this step.
- Not confirmed: no original self_test.py/fixtures for this folder were present in the tools listing supplied for this step, so there was no earlier failing check to reproduce; this self_test.py is newly written for this validator and may need alignment with any original if one exists in the repository.
- Very large files are read whole into memory; behaviour there is untested.
- URL checking is shape only; reachability is not checked.
