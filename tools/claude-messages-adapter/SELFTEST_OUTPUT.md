# Self-test of claude-messages-adapter

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-03T21:15:22Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47204563738
- Tested commit: c864d0e896da7fb66dee46c3a8e10f47aa52382a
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
