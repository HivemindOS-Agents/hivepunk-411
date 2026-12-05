# Self-test of hf-trending-audit

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-05T05:32:29Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47484326423
- Tested commit: 13f713d2336e6552bda20b60a7e0257bd5124b78
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
ok   tampered hash raises
ok   duplicate id exits 2
ok   wrong request URL exits 2
ok: 4 row(s), sha256 3d56cf1bf55fb4959a05e1757321f5d88ee1f8ee7cf5679d493d7129907df93d, source https://huggingface.co/api/datasets?sort=trendingScore&direction=-1
FAIL row_count mismatch exits 2
ok   missing required field exits 2
ok   missing file exits 2
SELF-TEST FAILED (1)
~~~
