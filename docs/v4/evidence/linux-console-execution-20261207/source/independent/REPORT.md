# Independent Linux fixed-fixture SOURCE review

**SOURCE GO** for exactly six files at commit `7b29053143dd470eb3aa09c785b3340a8d6e7ea2`. Reviewer: `/root/independent_issue15`, non-author. No unresolved source finding remains in this increment. Exact Git-object hashes and relevant original dependency bindings are preserved in `source-inputs.json`.

The new Linux dispatcher is an explicit trusted entry. The original dispatcher retains Darwin behavior and never falls back based on host OS or browser input. The browser cannot choose a backend, command, actor or path. The launcher change only documents this explicit trusted dependency; neither callable attests isolation or supplies a default invocation.

The Linux runner preserves original Store run-begin intent, operation ID, expected revision, actor and content binding. It uses only the pinned existing non-forking synthetic helper, fixed absolute Python with isolated/no-site flags and a clean environment. Protected direct-local workspace names, non-Linux hosts, helper drift and invalid/unbounded inputs are refused. Communication uses one deadline including stdin, with current authority guards and bounded cleanup of the owned child group. Ambiguous spawn or uncertain stop retains unknown; stopped/unknown original operations are not retried under a new identity. A finished replay must match its original synthetic backend, operation and content.

Console receipt checks and export admit only the exact additional `linux-fixed-synthetic-demo` marker. Original operation/receipt/provenance and lost-response preservation remain; export is not engineering acceptance. The existing Darwin path and its admission requirement are unchanged. I cross-read the original Store, storage and runner contracts to assess these boundaries.

## Validation performed

Manual non-author source/diff inspection, stdlib AST parsing and exact Git/current-file byte/hash comparison only. The six files contain **14 local-runner + 13 console integration methods = 27 prepared methods, all NOT_RUN**. Candidate imports, candidate execution, SSH and provider calls by this review: **0**. Intended real-process cases and explicitly injected faults are described accurately in the test sources; they are not runtime observations yet.

## Limits and next gate

This is only a fixed synthetic Linux source increment, not a general CLI/provider adapter or Linux execution-domain admission. Before any candidate import or execution, the complete controller/Store/Git/fixed-worker environment, exact inputs and bounded harness need separate independent review. The helper's owned-group observation is not all-writers-stopped proof for arbitrary native domains. Existing cooperative single-host Store assumptions remain. No installation, login, Worker registration, browser end-to-end journey, Gate acceptance, V4 Lite delivery or Issue #15 acceptance is established by this source review.
