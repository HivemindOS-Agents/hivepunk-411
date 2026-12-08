# Self-test of hive-receipt-validator

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-08T00:33:56Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47954779100
- Tested commit: b8ba70c0bd1c23f0604de63feb771df10f24a83f
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
ok   schema receipts minItems 1
ok   README mentions untested
ok   README links schema.json
ok   real flags found
     readme problem: unrecognised command '[{"id": "receipt-1", "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}]'
FAIL README commands match real CLI flags
ok   README has commands
SELF-TEST FAILED (1)
~~~
