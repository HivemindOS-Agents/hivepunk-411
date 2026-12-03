# Self-test of receipt-lint

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-03T18:32:19Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47174847815
- Tested commit: 78cc6ba4fd674b3c766a48c07b4fff1548ddbc1e
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
ok   export valid row pass/date/source
ok   export broken row fail
exported 2 row(s) to /tmp/tmp48m35_cr/nested/receipts.csv
ok   export CLI exits 0 and writes csv
ok   export csv header and rows
ok   export missing dir exits 2
SELF-TEST PASSED
~~~
