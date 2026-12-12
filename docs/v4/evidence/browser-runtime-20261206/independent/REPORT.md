# Independent real-browser execution result

**GO for five finite real-browser/HTTP cases: 5 passed, 0 failed.**
Non-author executor and reviewer: `/root/independent_issue15`.
Exact source/runtime review: `97261f4311eb5be01e9539c315f96d95f20c2851`.
The single independent invocation ran from 2026-12-06T16:05:01.516825+00:00 to
2026-12-06T16:05:02.771110+00:00; controller and container exited 0, stderr was empty.

## What actually ran

Chromium `156.0.8078.4`, Playwright `1.64.1` and Python `3.12.3` exercised the actual
served assets, native fetch, DOM clicks, ConsoleServer, ConsoleBootstrap and Store.
The five cases passed: initial same-origin capability handshake; real opaque-null
origin rejection; foreign-origin rejection; UI draft/register; and clean restart
with the original registration restored. No browser route interception, fabricated
Origin header, replaced fetch or mocked controller response was used.

Each negative correlated a native browser request from its expected frame with
exactly one actual original transport result: incoming Origin `null` or
`http://127.0.0.1:18744`, no bearer, HTTP 403, and no added controller call. The
browser-side fetch rejected and DevTools Origin metadata was absent; those facts
were retained as diagnostics, not treated as the server response or as passing
proof. The actual transport delegate returned the original response unchanged.

## Independently reconciled evidence

All original step-log hashes matched the journal. The reviewer decoded the
preserved synthetic Store and request-chain bytes using stdlib only, checked their
hashes and recomputed the registration intent and complete result. Initial Store
revision 0 became revision 1 with exactly one original registration operation.
The three immutable provenance versions linked correctly from the binding to the
head. Registered and restored Store bytes, original requests and chain bytes were
identical. Authorization, assignment and delivery counts remained zero.

The real browser exercised normal close/reopen with a new capability/context and
listener port 18745; original Store/bootstrap identity and operation were retained.
There was no automatic new draft/register. The screenshot is the actual registered
page viewport, reviewed visually for this evidence; it contains no browser bearer
or URL fragment. It is not a complete visual or accessibility assessment.

## Boundary and cleanup

All 39 same-PID preflight checks passed before candidate loading. The exact pinned
outer container used network-none, nonroot 65534, no new privileges, dropped
capabilities, readonly root/input, bounded tmpfs/shm, two CPUs, 2 GiB memory and
256 PIDs. No host ports, home directories, credentials or Docker socket were
mounted. Chromium's inner sandbox was explicitly disabled; it is not claimed as
an additional boundary. The fixed image and all 63 source inputs remained unchanged.

The journey recorded two browsers closed, two bootstrap contexts closed, three
service threads joined, 13 observed child identities gone and four exited adopted
children reaped. Reaping was not used to claim a live process stopped. Fixture
cleanup returned success. Original controller records then confirmed the owned
container exited 0, was not running/restarting/OOM-killed and was removed with
exit 0. The CID was `6f8f1317b2b21be215b41a756b6e1b8369eb20e5433cc3f5d0ba9d5f46f1337f`.
No second independent attempt or unrelated runtime operation was performed.

## Earlier failed attempts remain evidence

The first two author attempts failed because the no-referrer helper did not produce
its assumed null Origin: Chromium actually sent the same origin and the valid
request received 200. The third generated a real null request and actual 403, but
failed a DevTools header-visibility assertion. Those runs remain failed, with
outer container cleanup confirmed but full harness cleanup unverified. The final
measurement keeps native request/frame evidence and exact original server
Origin/no-bearer/403 checks; it does not substitute expected headers or relax the
product's Origin/CORP policy. Author-r4 and this independent run passed.

## Scope limits

This is the independently rerun finite handshake, registration and clean-restart
journey. Both cross-origin negatives use no bearer; this does not newly prove the
valid-bearer/null-Origin combination. It does not cover same-port restart,
interrupted/unknown-effect recovery, grant creation, worker or provider execution,
quality acceptance, M5/B1 admission, or complete V4 Lite/S15 delivery.

Private machine journals remain private. Public preflight, receipt and synthetic
Store/provenance records preserve original safe output bytes; inputs.json lists the
original private record hashes. RESULT.json is an independent projection, not a
replacement journal. No live project authority or credentials were read into this
synthetic browser test.
