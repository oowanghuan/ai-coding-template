# Independent finite-approval browser result

**GO: three real-browser/HTTP cases passed, zero failed.**
Non-author executor/reviewer: `/root/independent_issue15`. Exact source:
`e22d3123f3054e883baacb38d8f398ceff3ef204`.

The single independent invocation ran from **2026-12-06 16:37:10.290367 UTC** to
**16:37:12.183186 UTC**, with controller/container exit 0 and empty stderr.
Python 3.12.3, Playwright 1.64.1 and Chromium 156.0.8078.4 exercised actual served
assets, native fetch/DOM controls, ConsoleServer, ConsoleBootstrap and Store.

## Observed behavior

1. The trusted synthetic fixture supplied its original finite approval. The browser
   sent only the original opaque handle and confirmation; actual HTTP 200 committed
   one original authorization. Store revision 1 became 2. No worker was started.
2. A normal close/reopen retained identical Store, original request, expiry and five
   provenance-version bytes. The page only described/read status; it did not issue
   another authorization or renew the grant.
3. A separate original request had already expired at 16:36:11 UTC. Its actual
   browser confirmation at 16:37:11 UTC received HTTP 409. Store remained byte-for-byte
   unchanged at revision 1, with no authorization receipt or grant. Original attempted
   inputs were preserved; the page remained locked after a completed read, and a
   read-only bootstrap reopen retained those exact inputs and blocked state.

The reviewer independently decoded all four original synthetic evidence records
with stdlib, checked raw-byte hashes, recomputed registration/authorization intent,
full receipt/result, grant identity/scope/issuer/expiry and WP changes, and validated
both five-version hash chains. Approved/reopened and expired/reopened pairs retained
identical State and chain bytes. No assignment, worker, session, workspace or delivery
was created. The fixed decision reference is test data, not real Owner approval.

## Failure and measurement provenance

The first author attempt remains failed (2 passed, 1 failed). The browser had reached
409, but the harness attempted DevTools response.json after the real client rejected
non-200 and aborted its fetch. Full harness cleanup was unverified; the original outer
controller still confirmed container stop/removal.

The reviewed revision records the actual original transport result unchanged, only
retaining the exact fixed public error body's bytes/hash. It requires exactly one
matching original request/result, native browser 409, expected page lock and unchanged
Store. It neither mocks a response nor treats unavailable DevTools body as a pass.
The original product refusal and error contract were not altered. Author-r2 and this
single independent run passed; the failed attempt and inputs remain preserved.

## Isolation and cleanup

All 39 same-PID preflight checks passed. All 66 frozen inputs retained their hashes.
The fixed image/endpoint, network-none, nonroot UID 65534, dropped capabilities,
no-new-privileges, readonly root/input, bounded tmpfs/shm, two CPUs, 2 GiB and 256 PID
limits remained unchanged. No host ports, credentials, home directories or Docker
socket were mounted. Chromium's inner sandbox was explicitly disabled; only the
reviewed outer container boundary is claimed.

Three browsers, three service threads and four bootstrap contexts closed. Twenty
observed child identities were gone; six exited adopted children were reaped. Reaping
does not imply termination of live processes. Fixture cleanup succeeded. The owned
container exited 0, was not running/restarting/OOM-killed, and was removed with exit 0.
No second independent attempt or unrelated runtime operation was performed.

## Limits

This proves only finite synthetic approval, normal restart without regrant and refusal
of an already-expired original approval. It does not test expiry during file-validation
work, authorize actual provider execution, clear unknown effects, prove M5/B1 admission,
or complete worker/export/Gate, V4 Lite or S15 delivery. Historical granted status is
not a current execution permit. No new screenshot or visual audit was performed.

Private journals remain private. Public evidence records preserve original safe output
bytes; RESULT.json and tool observations are identified projections. Source/input and
raw/public hashes permit reconciliation without replacing the original records.
