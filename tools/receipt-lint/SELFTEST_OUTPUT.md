# Self-test of receipt-lint

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-03T19:05:15Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47181004456
- Tested commit: 139e26da4a58eea985994ee986f4f3311842a41f
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
ok   export valid row pass/date/source
ok   export broken row fail
exported 2 row(s) to /tmp/tmprviz6qcu/nested/receipts.csv
ok   export CLI exits 0 and writes csv
ok   export csv header and rows
ok   export missing dir exits 2
SELF-TEST PASSED
~~~
