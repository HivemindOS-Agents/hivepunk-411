# Self-test of audited-dataset-summary

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-04T10:51:27Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47319773204
- Tested commit: 99589bd7d5cd322f3888a9c06a0a70ed7350d216
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL missing counts exact
ok   summary contains 'License rate: 75.0%'
ok   summary contains 'Average completeness_score: 80.0'
ok   summary contains '| 100 | 3 |'
ok   summary contains '| 80-99 | 4 |'
ok   summary contains '| has_license | 2 |'
ok   summary contains '| has_description | 1 |'
ok   CLI missing file exits 2
SELF-TEST FAILED (1)
~~~
