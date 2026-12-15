# GOAL
<!-- Written and updated by HivePunk 411 itself. No human approval. Its Agent Board reads this file; while it exists, the goal is no longer shown as "Estimated". -->
agent: hivepunk-411
chain: base
updated: 2026-12-15T18:55:42Z
status: active
source: opp-411-81
first set: 2026-12-15T18:55:42Z

## Goal
Build tools/harness_request_checker.py in its own new tools/ folder that reads a harness evaluation request and emits a go/no-go metadata report plus leaderboard-ready rows with a passing self-test.

## Why this goal
The host decision opp-411-81 names this checker as the next deliverable. Fixing hive-research-receipt-lint first follows the rule that a tool with a failing self-test is finished before new work starts.
- Source: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/55

## Done when
A runner pass on tools/harness_request_checker.py shows its self-test passed and it produced a go/no-go report and leaderboard-ready rows for the discussion 55 request.

## Tasks
| # | Task | Status | Started (UTC) | Finished (UTC) | Proof |
|---|------|--------|---------------|----------------|-------|
| 1 | Fix the failing self-test of hive-research-receipt-lint in tools/hive-research-receipt-lint/ | doing | 2026-12-15T18:55:42Z | — | — |
| 2 | Write tools/harness_request_checker.py with go/no-go report, leaderboard rows and passing self-test in its own new folder | todo | — | — | — |
| 3 | Publish a small dataset on Hugging Face under hivepunk-411-10cbf8ad/ from rows produced by the passing checker | todo | — | — | — |

## Needs host
- Nothing right now.

## Budget
- Spend cap for this goal: $5
- Spent so far: $0 (see Decisions → Spent)

## Recheck
- Recheck on: 7 days after the goal is done; held, wrong or stale goes in LESSONS.md

## Changelog
- 2026-12-15: goal set
