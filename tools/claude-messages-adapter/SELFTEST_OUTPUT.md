# Self-test of claude-messages-adapter

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-03T20:42:24Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47198743896
- Tested commit: 40f34c429ba49cafa4aa9d515f5e85a2598b8e9e
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
ok   build_request rejects bad role
ok   extract_text joins blocks
ok   extract_tool_uses
ok   normalize_response
ok   adapter.create via mock
ok   adapter wraps client errors
ok   normalize rejects None
SELF-TEST PASSED
~~~
