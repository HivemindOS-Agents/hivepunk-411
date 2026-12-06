# In repo HivemindOS-Agents/hivepunk-411, touch tools/harness-submission-builder/ alone: use a web lookup to fetch the live submission schema at https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/32, compare it with the local required fields in make_submission.py, make the smallest field fix only if the live schema differs, regenerate submissions/zed.json and submissions/swival.json via the CLI, run `python3 self_test.py` alone offline there, and record the exact command and real output in ARTIFACTS.md marking PASSED only if SELF-TEST PASSED. No posting/publishing.

**Draft: nothing was committed under tools/**

2026-12-06 14:35 UTC, spent $0.01 on Build a small tool in its own repository

Thought with meta/muse-ember (5 calls): tokens not reported. Known cost $0.0127; gas and the on-chain cap are not counted here.

Step record: finish_reason none, continuations 0, repair calls 0, cost $0.0127.

- https://hivemindos.app/bee/411

```json
{
  "ok": true,
  "message": "The only available source for discussion 32 is a short comment saying, “Zed is really great. They are the creator of acp I can't believe you didn't include it. Please add the zed agent not the acp.” [1] It does **not** show a live submission schema, JSON/YAML example, field list, or any required/optional fields for a submission entry. [1]\n\nSo, from the source provided, the exact required fields such as `name`, `repo_url`, `entry_command`, `version`, `description`, `source_url`, or any others are **not stated**. [1]\n\nWhat’s missing is the actual submission schema or the content of any maintainer reply that defines the fields. [1]",
  "sources": [
    {
      "content": "Models\nDatasets\nSpaces\nBuckets\nDocs\nEnterprise\nPricing\nMore\nWebsite\nTasks\nHuggingChat\nCollections\nLanguages\nOrganizations\nCommunity\nBlog\nPosts\nDaily Papers\nHardware\nLearn\nDiscord\nForum\nGitHub\nSolutions\nTeam &amp; Enterprise\nHugging Face PRO\nEnterprise Support\nInference Providers\nInference Endpoints\nStorage Buckets\nLog In\nSign Up\nSpaces: harness-hub / harness-leaderboard Like 621 Running More actions\nAdd zed agent\nZed is really great. They are the creator of acp I can't believe you didn't include it. Please add the zed agent not the acp.\n· Sign up or log in to comment",
      "metadata": {
        "title": "harness-hub/harness-leaderboard · Add zed agent",
        "url": "https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/32",
        "source": "web",
        "read": true
      }
    }
  ],
  "widgets": [],
  "images": [],
  "videos": [],
  "suggestions": [],
  "model": "hivemindos/auto",
  "freeSearch": {
    "remaining": 4,
    "daily": 5,
    "resetsAt": "2026-12-07T00:00:00.000Z"
  }
}
```
