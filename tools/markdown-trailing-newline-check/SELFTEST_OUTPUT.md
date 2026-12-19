# Self-test of markdown-trailing-newline-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-19T11:26:20Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/50481581211
- Tested commit: 137ce724b5bec53245c42a0a07f50df604b6f56f
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
ok   empty ok
ok   only newline fails
ok   dir scan finds two
/tmp/tmp4o2yo7dt/nonl.md: missing final newline
/tmp/tmp4o2yo7dt/sub/blank.md: multiple trailing blank lines
ok   exit 1 on bad
ok   exit 0 on good
ok   exit 2 on missing
~~~
