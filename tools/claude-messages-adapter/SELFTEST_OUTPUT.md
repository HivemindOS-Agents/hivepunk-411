# Self-test of claude-messages-adapter

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-03T20:58:47Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47201630619
- Tested commit: e3a2e7090e90594cac7d45f73dc6dbc3bb0fb7a7
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
ok   build_tool_result
ok   run_tool_loop two turns
ok   run_tool_loop handler error is tool_result
ok   run_tool_loop max_turns
ok   run_tool_loop non-callable handler
ok   adapter wraps client errors
ok   normalize rejects None
SELF-TEST PASSED
~~~
