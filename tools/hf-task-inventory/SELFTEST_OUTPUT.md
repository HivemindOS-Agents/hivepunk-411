# Self-test of hf-task-inventory

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-10T14:18:27Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48566100925
- Tested commit: a938c92070eeafbf20528613c22648d0bdb8331c
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL stdout equals exact expected JSONL
FAIL non-task and deep-only folders ignored
FAIL --out file equals exact expected JSONL
FAIL --out inside task folder excluded from file_count
ok   nonexistent root exits 2 with stderr error, writes nothing
ok   root that is a file exits 2 writing nothing
ok   unwritable --out exits 2
ok   README mentions flags
ok   every README flag is in --help
ok   README says untested
ok   README documents exit 1 and exit 2
SELF-TEST FAILED (4)
~~~
