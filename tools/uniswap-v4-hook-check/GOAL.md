# GOAL: uniswap-v4-hook-check

opportunity: opp-411-21 (feat(integration): evaluate a venue-owned Uniswap v4 compliance hook)

Issue named in the ask: https://github.com/decipherhub/corner-store/issues/179 (exact wording not confirmed from here)

## Goal

A read-only, local, static scanner that reports which Uniswap v4 hook-compatibility points and which venue-owned compliance-hook points appear in a local checkout of a reference AMM path. It never modifies the scanned tree or any upstream repository and makes no network calls.

## Entries

1. Base scanner (recorded before building): 14 hook-compatibility points, text and --json output, --fail-if-missing.
2. Compliance extension (recorded before building): --compliance, 7 compliance points with covered / partial / gap verdicts.
3. Report extension (recorded before building): --report PATH Markdown report, --fail-if-compliance-gap.
4. Self-test repair (this step): the self-test and this file were not committed in step 3 because of the host's file and size limits. This step commits only self_test.py, GOAL.md and ARTIFACTS.md. hook_check.py and README.md are unchanged.

## Status

- hook_check.py with --compliance, --report and --fail-if-compliance-gap: committed in step 3.
- self_test.py, compact version covering the Markdown render, the report file under a new parent directory, the --report CLI output and the --fail-if-compliance-gap exit codes (1 on an empty fixture, 0 on a full one): committed this step. It was written but not run by me; the host runs it, and the result is in SELFTEST_OUTPUT.md.
- Untested: a scan of a real reference AMM checkout; whether the point list matches issue #179; whether the compliance verdicts match any venue policy; whether a generated report is accepted by any downstream review.

## Left for the owner

Run hook_check.py against a real local checkout of the reference AMM path and confirm the point list against issue #179 and the venue's compliance requirements.
