# Independent goal-reconciliation candidate review

**SOURCE GO at `6c7054090c872bb86988bd4c1efe1cdf58a9aa9c`. Behavioral acceptance is NOT_RUN; deployment and runtime admission remain blocked.**

Reviewer: `/root/independent_issue15`, non-author model source reviewer. Prior R2 commit `06cadf4f719b3f88776df5f9dd3e7d3a037df4d7` is preserved. The final package has 10 exact Git-bound inputs in `source-inputs.json`, including four Python-text files parsed using stdlib AST only. No candidate was imported, no test or IPC/model/provider call ran, and no installed file was modified by this review.

## Findings corrected in source

1. **R1 — control-purpose injection:** an extra public task `purpose` field could select the PMO message without going through the WP-004 grant selector. Public `purpose` is now rejected; control purpose comes only from internal selection. A scoped negative case is prepared.
2. **R2 — narrative changes refilled the fingerprint:** blocker/next-condition/minimum-unblock prose could produce a fresh notification without new facts. These narrative fields are now excluded while still required in the goal-review record. A same-evidence rewrite case is prepared.
3. **R3 — duplicated references looked new:** task evidence lists allowed duplicate entries. Only the new goal basis now sorts a set of evidence references, preserving original ordinary-task progress/two-slot behavior. A duplicate-reference case is prepared.

These are static counterexamples and static corrections, not executed failures or passing regressions. Initial findings and the author's intermediate source-check identities remain preserved.

## Final finite contract

An optional v2 `goal_review` remains in the original Work Packages authority. Missing/stale/insufficient declared evidence, uncovered pending work or information/decomposition gaps produce a diagnostic requiring bounded PMO reconciliation. Unchanged declared blockers with evidence, responsibility, minimum release action and future condition can produce `legitimate_wait`. A complete declaration is explicitly `completion_verified=false`; a finite done list is never product acceptance.

No Ready task is fabricated. The control notice uses a reserved internal ID/purpose and requires zero eligible ordinary tasks, the existing explicit OD-10 goal grant covering WP-004, running control, the existing bound session and original resource/Owner/queue conditions. Ordinary Ready tasks keep priority and their original two same-progress slots. Legacy expiry and numeric caps are not renewed without the previously registered explicit goal grant.

Goal notices use one normalized fingerprint across the whole existing history. New HEAD/batch/time, ACK, milestone/checkpoint/next-action prose, blocker/release-condition prose or duplicate evidence references do not by themselves create another same-fact observation. An actual declared due-gap transition is represented separately; moving an already overdue timestamp does not buy a slot. Fingerprints do not independently prove that declared evidence or semantic changes are real.

Unacknowledged prior records remain global blockers. Unknown add/start is not replayed. A known queued goal can start only with the original batch/head/authorization/fingerprint and exact queue ID/client/input, after resource, authority, latest queue and binding checks. There is still no atomic queue compare-and-swap; the inherited final-read race limitation is not eliminated. Changed authority preserves the queued record for foreground reconciliation.

## Verification and limits

**26 fake-RPC methods are prepared; 0 ran.** Their scenarios cover finite-done versus whole-goal completion, zero Ready without comments, legitimate waiting, due conditions, deduplication, cooldown, scope injection, expired task authority, original task slots, unknown delivery and queued recovery. Inherited fixture source identities are recorded, but no old result is counted as proof of this candidate. Future admitted regression must explicitly replace two obsolete finite-list semantic expectations.

Read-only installed source hashes still equal the original baseline:

- continuation: `27562c19ae78f6e85f9c99c425bb8133dd771de00cf6766fca83b250b1273bcf`
- poll: `0254ed1990984f5c2da5ae2e224056e1b7d8d54e2130338a0b6bd7811117e918`
- session delivery: `f2e399049a093737d653d83c5807a56cb09a318f078b1abcc939557fd819fa7b`

The latter two candidate copies are byte-identical to installed source; the revised continuation is not deployed. No remaining source blocker was identified in this finite scope. This is not independent verification of declared blocker truth, a new execution authorization, a runtime admission, a natural scheduling result or S15 completion. It does not create more slots for an ordinary Ready task that exhausted its original no-progress protection, and it does not resolve the current M5/B1 execution boundary.
