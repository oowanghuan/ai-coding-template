# Independent B2 launcher pre-review

**GO to submit this exact one-shot package for separate Owner approval. NOT approval to execute; NOT environment admission.**

Reviewer: `/root/independent_issue15`, non-author model reviewer. Review method: text/diff inspection, stdlib AST and JSON parsing, source hashing, and read-only access to the original B1 journal. No candidate import, test, simulated runner, Docker command, container or provider was executed.

| Exact input | SHA-256 |
|---|---|
| Revised launcher | `938e4546d3a689db05778db800a2e84307104cb07c513629e42b27cf0946f68e` |
| Revised plan | `08c29d273a9e7695e23265c2d5f5607091a0c05914e621a92ceeb98fae89e599` |
| Fixed original diagnostic probe | `c1e2b006c15592f5789145af4b5636a698f289f8156d216bddeaf6d445e27e6f` |
| Reviewed B1 launcher basis | `38335333af5c200593e88bf3bfa04effd59bbf9d962c280ff14bdfb466d7d890` |

The new package was reviewed by exact content hash before its Git commit; `source-inputs.json` records this explicitly. This report must not be attributed to a later changed package.

## Finding resolved before recommendation

The initial launcher `d63cb3e4…` set cleanup to the overall start+240-second deadline but did not independently enforce its journal's 60-second cleanup budget. It could therefore allow more than 60 seconds of cleanup if observation finished early. Initial decision was **REVISE**, preserved in `initial-review.json`.

The revised launcher caps first cleanup entry at `min(start+240, cleanup_entry+60)` and never resets that deadline. The plan now describes both limits. This is a static correction, not an executed timing result. Blocking filesystem/OS operations are not hard real-time bounded, and owned CLI process reaping may add up to five seconds per call.

## Reviewed finite boundary

The exact create argv equals the previously reviewed network-diagnostic proposal. The fixed Docker binary, local socket, cached ARM64 image digest, network/IPC none, non-root identity, dropped capabilities, builtin seccomp, no-new-privileges, read-only root/input, tmpfs and CPU/memory/PID limits remain unchanged. There is no image pull path, credential inheritance, extra capability, port/device/socket mount, provider or native CLI payload. The original 30-line probe only observes bounded interface/namespace/mount views; it makes no connection or namespace modification.

The nonce and each external-call intent are saved before invocation. The single created CID is checked with operation/scope labels and the effective boundary before starting or cleaning it. Unknown create does not get adopted or started. Unknown attach after confirmed ownership permits only the same bounded cleanup. Existing journals permit read-only reconciliation, not another create/start/stop/remove. Partial evidence without a journal blocks instead of creating a replacement operation.

Cleanup permits one stop of the observed running owned CID, then rechecks that exact CID and boundary. Only a stopped, non-restarting observation is saved before non-force removal. There is no separate Docker kill, second stop, pruning or force-rm path. An unknown removal is not replayed. A crash, interruption, storage failure or deadline exhaustion can leave an unresolved CID; the package does not claim guaranteed cleanup.

The B1 journal was read without modification: operation `69b6d7b9a1d14e80b185b3211745dc19`, false environment/native flags, final exact-CID rm observed exit 0. That historical result does not prove the current daemon or image state; current read-only preflight remains required after authorization.

## Before execution

Owner must separately authorize **one invocation of these exact reviewed hashes**. The original B1 allowance is consumed. Lead must verify promoted bytes, fixed binary/socket and B2 evidence conflicts while preserving B1 data; a missing or unverifiable cached image blocks without download. Preserve the actual command, raw logs, original operation/CID and cleanup result for review. No automatic second diagnostic is authorized.

Exit 0 would mean only that a bounded diagnostic report completed and exact-CID cleanup was observed. Both `environment_probe_passed` and `native_boundary_admitted` remain false. Original nested-namespace EPERM and M5 A01 failure remain unresolved. This recommendation grants no generic candidate/native/provider execution and no Lite, Alpha or Issue #15 acceptance.
