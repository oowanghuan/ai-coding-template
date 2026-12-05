# Independent M5 diagnostic source review

**SOURCE GO for submitting this exact single-observation package to Owner approval.**
Reviewed Git commit: `8160eb786f6b3a2092c9ffeee1fc039a99884578`.
Reviewer: `/root/independent_issue15`, non-author. This report is not execution
approval, deployment, environment admission, or a passing runtime result.

The eight reviewed Git blobs and SHA256 values are in `source-inputs.json`.
The launcher is `59cf908da26681f476f99c51b82346a64449a665e38d584656bb15c474817ed1`;
its launch plan is `7969b1488d9221f10c7d7ed41912f1856f9540e85655f0d19933b91b4507f380`.
No unresolved source blocker was found in this finite package.

## Evidence and exact change

The original preserved profile, wrapper, output, positive control, cleanup and
result hashes were independently matched. That outer profile contains no sysctl
allow rule or import. Its actual owned-marker result showed rc 0 / errno 0 and
marker visible; nine accompanying checks did not establish environment isolation.
Basic BSD process metadata visibility alone was not the environment failure.
The original target's recorded cleanup exit was -15; old failure records remain.

The normalized baseline differs only in the two path placeholders. The new policy
then replaces exactly `(allow process*)` with `(allow process-exec process-fork)`.
All other permissions and denials remain. Existing local profile spelling supports
this as a source proposal, not a compiled or effective policy. The broad wildcard
is a hypothesis, not a proven cause; no explicit sysctl rule can be blamed from
these original bytes.

The canary derivation was reconstructed from the old wrapper. Its deliberate
oracle improvement scans the initialized buffer even on syscall error and reports
only whether the public marker occurs. It retains ten observations, including one
expected-denied connect to `127.0.0.1:9`. No JSC or product continuation remains.

## Controller review

The exact source and system-binary pins, scope hash, fixed paths and manifest were
cross-checked. External approval is a trusted foreground verification duty:
registration of reference strings and hashes does not itself prove a real Owner
decision. No approval or stage is created by this review.

A fixed exclusive operation directory reserves the attempt before either child
start; interrupted or existing state cannot be retried under this controller or
renamed to replenish approval. Only the clean-environment owned target and pinned
system control can start. Original intent, approval, raw output, controls and
cleanup are preserved. The same live owned PID is checked before and after, and
PID/PGID/SID observations preserve the original relation without setsid.

Success requires the precise EPERM negative oracle, both successful host positives,
all ten checks, exact output shape, zero probe exit, empty stderr, invariant input
and binary hashes, observed process relation and confirmed owned cleanup. A launch,
parse, timeout, unexpected errno, missing observation or persistence failure is
not evidence of isolation. No arbitrary process/environment reads are accepted.

Independent cleanup findings were resolved in the final source: initial polling is
inside its exception guard, so an error returns unknown rather than skipping the
other owned cleanup; the first probe cleanup result is reused instead of issuing
another set of signals in finally. PIPE capture matches the original observation
and avoids introducing a writable inherited ROOT log descriptor. Available
interrupted output is retained; unknown capture cannot pass.

## Validation and limits

Actual work in this review: text/control-flow review, exact Git/hash/JSON checks,
and stdlib AST parsing of two Python source artifacts. Candidate imports, tests,
probe launches, browser/server/container/provider runs and policy changes: **0**.
All behavioral expectations above are static findings, not executed test results.

The 0400 marker/source modes can themselves explain write-denied observations;
those checks alone do not prove Seatbelt denied writes. The unchanged-source
check detects alterations but cannot undo them. A controller crash, power loss or
uncatchable termination may leave uncertain effects; journals must remain unknown
and must not be replayed. This is not protection against a malicious same-UID
writer, nor proof that all process-information access is blocked.

Only a separately approved exact observation may resolve whether this variant
blocks this particular environment-read counterexample. Even a positive result
will not prove general M5/A01 admission, product compatibility, provider admission,
HTTP/browser/runner safety, all-writer fencing, or complete V4 Lite/S15 acceptance.
The current runtime block remains.
