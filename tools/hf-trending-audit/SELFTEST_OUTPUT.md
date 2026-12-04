# Self-test of hf-trending-audit

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-04T09:23:21Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47306004788
- Tested commit: dde6f574b9061c618a224890a58a0f7754ac0e8c
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL sparse score 0
ok   multi-license joined
ok   zero-signal missing item
FAIL summary counts
rows=8 with_license=6 without_license=2 avg_score=80.0
ok   CLI exits 0
ok   JSONL 8 rows roundtrip
ok   CSV 8 rows, bool as True/False
SELF-TEST FAILED (2)
~~~
