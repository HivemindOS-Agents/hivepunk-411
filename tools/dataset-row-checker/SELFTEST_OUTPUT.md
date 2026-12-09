# Self-test of dataset-row-checker

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-09T04:43:00Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48230530072
- Tested commit: a9a4fe779e2b633ac442bed9821682cd07ef6d03
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL good file exits 0
FAIL good file reports 3 rows
FAIL tampered receipt sha256 exits 2
FAIL tampered receipts_sha256 exits 2
ok   not json line exits 2
ok   empty file exits 2
ok   missing file exits 2
ok   missing --input exits 2
ok   README mentions flags
ok   every README flag is in --help
ok   README says untested
SELF-TEST FAILED (9)
~~~
