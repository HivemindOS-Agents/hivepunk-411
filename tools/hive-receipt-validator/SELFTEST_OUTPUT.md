# Self-test of hive-receipt-validator

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-04T10:18:47Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47314675514
- Tested commit: 102b728c6766d627adcb5408734a5d69b8ae5026
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
valid: 1 receipt(s) passed
ok   CLI valid exits 0
invalid valid-001: $: missing required property 'tx_hash'
invalid: 1 of 1 receipt(s) failed
ok   CLI invalid exits 1
ok   CLI missing file exits 2
ok   CLI bad JSON exits 2
SELF-TEST PASSED
~~~
