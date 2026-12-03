# Self-test of qwen-backlog-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-03T21:36:04Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47208282786
- Tested commit: 45337b73140bdd0e834f05787c2bc4585b088515
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL de-duplicates repeated line
ok   empty string -> no entries
ok   scan shape/count
ok   write_json round-trip
wrote /tmp/tmpy7usf3ym/o.json (4 Qwen entries)
ok   main --input exits 0
ok   main --input writes entries
ok   main missing input exits 2
SELF-TEST FAILED (1)
~~~
