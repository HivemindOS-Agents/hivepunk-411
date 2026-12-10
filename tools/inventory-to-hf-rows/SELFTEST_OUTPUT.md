# Self-test of inventory-to-hf-rows

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-10T17:00:34Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48599766460
- Tested commit: b826f99884979ed8a2de445c5b4c7ef6ea2a54a0
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
ok   malformed stdin exits 2 writing nothing
ok   missing input file exits 2 writing nothing
ok   unwritable --out exits 2
ok   README mentions flags
ok   every README flag is in --help
ok   README says untested
ok   README documents exit 1 and exit 2
SELF-TEST PASSED
~~~
