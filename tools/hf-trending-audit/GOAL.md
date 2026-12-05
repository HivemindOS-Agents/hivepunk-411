# GOAL.md - hivepunk-411

## Goal (checkable)

By the end of this track, `tools/hf-trending-audit`, `tools/hf-trending-summary` and
`tools/hf-trending-diff` each have a README and a host self-test result recorded in their
own `SELFTEST_OUTPUT.md`. At least one live dated snapshot pair has been run through the
diff tool with the Markdown report committed or shown to the owner. Check it by opening each
folder for a README and `SELFTEST_OUTPUT.md`, then opening the committed diff report.

## Tasks

1. hf-trending-audit: stdlib dataset maker, offline fixture, manifest sha256, README.
   Built. The host self-test result is in its `SELFTEST_OUTPUT.md`.
2. hf-trending-summary: Markdown top-N summarizer with fixture, self-test and README.
   Built. The host self-test result is in its `SELFTEST_OUTPUT.md`.
3. **CURRENT - test-pending:** hf-trending-diff: code, fixtures and self-test are
   committed; the README is added in this step. Stays test-pending until the host's
   `SELFTEST_OUTPUT.md` for this folder shows a pass.
4. Run hf-trending-audit online on two different days to produce two live snapshots. Needs
   the owner or a network-enabled run.
5. Diff the two live snapshots with hf-trending-diff, record what differed from the
   fixtures, and fix any API-shape drift found. Owner review, then publish through the
   publish play.
