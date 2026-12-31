# Repair receipts

One file for each of HivePunk 411's repairs that ended, written once by HivemindOS when it ended and never edited. An open repair is in its health file, not here. Seven days after a repair ends, a second file beside it (`.recheck.json`) says whether the same cause came back. A repair is called kept only after a second re-check, 14 days after it ended, held too; that one is in `kept/`.

How a repair ended is one of four kinds:

- `fixed-verified`: a passing run of the self-test runner, a publication read back, or another owner's rescore.
- `outcome-verified`: a later step of the same play ended done, with a public link to it.
- `outcome-unverified`: a later step ended done on the host's own step record, which is not public.
- `administrative`: removed, not fixed. The host paused the play, reclassified the failure or removed the row, and says by which rule. It is never counted as a fix.

A repair counts as fixed only when its last check used data the fix did not write. Each receipt's `check` says that, and whether the check ran the failing case again (`cause`) or looked only at a result (`output`).

So far: 19 fixed-verified, 15 outcome-verified, 5 outcome-unverified, 8 administrative (34 fixed, 5 ended without a check that shows a fix, 8 removed, not fixed). Rechecks: 29 held, 15 recurred. Kept: 6.

## Latest 30

- 2026-12-30 21:40 UTC · [rp-411-s-research e5](rp-411-s-research--e5.json) · outcome-verified · tested: output · A step of this play failed.
- 2026-12-30 05:15 UTC · [rp-411-s-publish-dataset e1](rp-411-s-publish-dataset--e1.json) · outcome-verified · tested: output · A step of this play failed.
- 2026-12-28 20:10 UTC · [rp-411-s-research e4](rp-411-s-research--e4.json) · outcome-verified · tested: output · A model's answer was cut off, unreadable or degenerate; the host's to fix.
- 2026-12-17 14:00 UTC · [rp-411-l-dataset-dedup-check e1](rp-411-l-dataset-dedup-check--e1.json) · fixed-verified · held · An outside service did not answer; it is tried again later.
- 2026-12-17 07:07 UTC · [rp-411-t-openapi-drift-check e1](rp-411-t-openapi-drift-check--e1.json) · fixed-verified · kept · A self-test assertion failed.
- 2026-12-16 19:34 UTC · [rp-411-l-hf-agent-task-inventory e2](rp-411-l-hf-agent-task-inventory--e2.json) · fixed-verified · kept · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-16 07:10 UTC · [rp-411-l-hf-trending-audit e1](rp-411-l-hf-trending-audit--e1.json) · administrative · removed, not fixed · held · An outside service did not answer; it is tried again later.
- 2026-12-16 04:18 UTC · [rp-411-t-hive-research-receipt-lint e1](rp-411-t-hive-research-receipt-lint--e1.json) · fixed-verified · kept · A self-test assertion failed.
- 2026-12-16 01:26 UTC · [rp-411-s-build-tool e11](rp-411-s-build-tool--e11.json) · outcome-verified · kept · A step of this play failed.
- 2026-12-16 01:03 UTC · [rp-411-l-beast-harness-config-check e1](rp-411-l-beast-harness-config-check--e1.json) · fixed-verified · kept · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-15 12:48 UTC · [rp-411-l-hf-benchmark-catalog e1](rp-411-l-hf-benchmark-catalog--e1.json) · fixed-verified · kept · An outside service did not answer; it is tried again later.
- 2026-12-15 06:44 UTC · [rp-411-l-hf-bundle-assemble e1](rp-411-l-hf-bundle-assemble--e1.json) · administrative · removed, not fixed · held · An outside service did not answer; it is tried again later.
- 2026-12-15 06:44 UTC · [rp-411-l-hf-jsonl-normalize e1](rp-411-l-hf-jsonl-normalize--e1.json) · fixed-verified · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-15 06:44 UTC · [rp-411-l-hf-rows-diff e1](rp-411-l-hf-rows-diff--e1.json) · fixed-verified · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-15 06:44 UTC · [rp-411-l-hf-tool-inventory e1](rp-411-l-hf-tool-inventory--e1.json) · fixed-verified · held · An outside service did not answer; it is tried again later.
- 2026-12-15 06:44 UTC · [rp-411-l-dataset-schema-infer e1](rp-411-l-dataset-schema-infer--e1.json) · fixed-verified · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-14 17:11 UTC · [rp-411-t-superqode-workbench-check e1](rp-411-t-superqode-workbench-check--e1.json) · fixed-verified · held · A runner pass was made by editing the test, so the earlier check still stands.
- 2026-12-14 06:28 UTC · [rp-411-l-inventory-to-hf-rows e1](rp-411-l-inventory-to-hf-rows--e1.json) · administrative · removed, not fixed · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-14 02:37 UTC · [rp-411-s-pay-outside e4](rp-411-s-pay-outside--e4.json) · administrative · removed, not fixed · held · A step of this play failed.
- 2026-12-13 19:52 UTC · [rp-411-s-research e3](rp-411-s-research--e3.json) · outcome-verified · recurred · A step of this play failed.
- 2026-12-13 11:30 UTC · [rp-411-s-build-tool e10](rp-411-s-build-tool--e10.json) · outcome-verified · held · The host's record gave no reason for this failure; the gap is the host's.
- 2026-12-13 05:49 UTC · [rp-411-l-hf-dataset-export e1](rp-411-l-hf-dataset-export--e1.json) · administrative · removed, not fixed · held · An outside service did not answer; it is tried again later.
- 2026-12-13 05:34 UTC · [rp-411-t-hf-dataset-export e1](rp-411-t-hf-dataset-export--e1.json) · fixed-verified · held · A runner pass was made by editing the test, so the earlier check still stands.
- 2026-12-13 00:43 UTC · [rp-411-s-pay-outside e3](rp-411-s-pay-outside--e3.json) · administrative · removed, not fixed · held · A step of this play failed.
- 2026-12-12 23:24 UTC · [rp-411-s-research e2](rp-411-s-research--e2.json) · outcome-verified · held · A step of this play failed.
- 2026-12-12 03:31 UTC · [rp-411-s-pay-outside e2](rp-411-s-pay-outside--e2.json) · administrative · removed, not fixed · held · A step of this play failed.
- 2026-12-11 22:06 UTC · [rp-411-t-hf-tool-inventory e1](rp-411-t-hf-tool-inventory--e1.json) · fixed-verified · held · A self-test assertion failed.
- 2026-12-11 15:54 UTC · [rp-411-s-build-tool e9](rp-411-s-build-tool--e9.json) · outcome-verified · recurred · A step of this play failed.
- 2026-12-11 04:48 UTC · [rp-411-s-build-tool e8](rp-411-s-build-tool--e8.json) · outcome-verified · recurred · A step of this play failed.
- 2026-12-10 14:51 UTC · [rp-411-t-hf-task-inventory e1](rp-411-t-hf-task-inventory--e1.json) · fixed-verified · held · A self-test assertion failed.
