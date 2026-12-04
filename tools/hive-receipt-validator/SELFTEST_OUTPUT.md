# Self-test of hive-receipt-validator

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-04T12:46:27Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47337293805
- Tested commit: 3ca3985a2c769656f836401477e96af4f2af37ec
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL sample file all valid
valid: 1 receipt(s) passed
ok   CLI valid exits 0
invalid hive-valid-001: $: missing required property 'tx_hash'
invalid: 1 of 1 receipt(s) failed
ok   CLI invalid exits 1
ok   CLI missing file exits 2
ok   CLI bad JSON exits 2
SELF-TEST FAILED (1)
~~~
