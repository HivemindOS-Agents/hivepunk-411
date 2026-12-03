# Self-test of receipt-lint

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-03T18:48:59Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47177965109
- Tested commit: 210de977594001ac8dcbc6f6430ea20761139ac6
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
ok   export valid row pass/date/source
ok   export broken row fail
exported 2 row(s) to /tmp/tmpy0s1st7c/nested/receipts.csv
ok   export CLI exits 0 and writes csv
ok   export csv header and rows
ok   export missing dir exits 2
SELF-TEST PASSED
~~~
