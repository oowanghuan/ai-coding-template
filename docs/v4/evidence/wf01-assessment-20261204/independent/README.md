# Independent WF-01 proposal review

**Proposal GO for exact `0161e874e8b3b06ea341337712445a0d70482032`.** Author `/root`; non-author reviewer `/root/independent_issue15`. Baseline `bd7393f76120743f2f90d5affe964396cadc8799`. This is a static review of three existing documents, not implementation, deployment, authorization or runtime acceptance.

The reviewer compared 16 exact Git inputs across the proposal, Owner decisions, original ledger, protocol schema/core, local Store/storage/lifecycle/handoff, and registry/runspec/invocation/StoreBinding/factory. Fourteen review checks and input hashes are recorded in `REPORT.json`. No tests, candidate imports, provider/native IPC calls, configuration changes or source edits were performed.

## Revision preserved

Initial exact `5939c86bfd5d6a9e24271e174f63490638ed3d72` received **REVISE (WF01-R1)**. Section 16.4 said uncertain former-writer isolation/write outcome could fall back to manual single-writer scheduling. Manual mode cannot establish exclusive authority while another writer or committed permit remains unknown.

The author corrected that sentence at `0161e874`: stop all new claims, permits and takeover; remain read-only or perform manual reconciliation/isolation only; resume either manual or automatic scheduling only after the former writer loses authority and unknown writes are reconciled. The exact initial finding and revision diff are retained. No other source changed in the corrective commit.

## Findings and scope

- Current Host identity/environment, per-Worker slots, pending provider context, trusted local identity references, tri-state adapter capabilities and fixed invocation boundaries are accurately distinguished from missing Device capacity, browser/profile/account/tool exclusivity and remote authentication.
- The proposed complete conflict set, one-authority resource binding, project/tenant scope, trusted alias normalization and shared current-account exclusion are appropriate invariants. They remain unimplemented; local flock and Issue read-before-write are not presented as distributed locks.
- OD-02 A remains an unapproved recommendation. The plan requires precise authority fields, a protected sole writer and durable permit reconciliation; it does not enable a second primary, offline permits or automatic failover.
- Lease expiry, main-process exit, local fencing and retries are correctly separated from all-writer stop and external-effect reconciliation. Original operation identities and unknowns survive migration/rollback; a downgrade cannot erase constraints or revive old authority.
- The two-node sequence is bounded to readiness records, exact launcher admission and initially one slot per device. WF-C1–WF-C11 remain **not_run**, with authority/readiness/implementation blockers explicit. No physical node, account, service or provider was admitted by these documents.
- Infrastructure execution facts, Coding engineering gates/signoff, Runtime SOP/tool selection and business acceptance remain separate. Existing WP/Git runspec is not relabelled as a ready generic business-task protocol. Local Lite work remains on its current authorized path.

Concrete implementation must later resolve exact resource identities/access compatibility, authenticated node enrollment, authority persistence/permit recovery, and adapter-specific platform/account/data boundaries before its relevant tests or deployment. These are implementation admission conditions already bounded by the proposal, not additional completed capabilities or new approvals.

## Natural pulse audit

The reviewer independently compared all 164 `(comment ID, body)` pairs with the checkpoint cache from 05:43:29 UTC: all unchanged. Exact bd7393f ledger bytes match the 05:55 run and continuation. Quality CLI was done; WF-01 assessment was the ready dependent task. Queue and ACK event/thread/client/input fingerprints match; ACK remains `completed=false`.

The run says **other queue entries take precedence**. This supports recorded state-driven queued delivery and a matching ACK record, not broker idle start, absence of all foreground interaction or complete #15 acceptance. No ACK or IPC was performed by this verifier.

`REPORT.json`, `INITIAL_REVISE.json`, `revision.diff` and the compact natural-pulse audit preserve the result. Public copies redact home and private session/client/queue identifiers. `FILE-MANIFEST.json` records original and public hashes; embedded hashes refer to original bytes. No full source tree or Issue bodies are duplicated.
