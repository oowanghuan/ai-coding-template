# Independent execution result: sixteen bridge cases

**GO for these sixteen Node cases only: 16 passed, 0 failed.**
Non-author executor/reviewer: `/root/independent_issue15`.
Product source: `c9bd60ff6c4434661947240590db4d31d769af89`.
Exact runtime package: `70845f5e875a9ac2ad52d6fbc968c6040d9e03e3`.

The independently started container used the same frozen inputs as the successful
author-r2 run, under the original Owner OD-12 authorization. It ran once from
2026-12-06T13:50:52.569418+00:00 to 2026-12-06T13:50:52.789782+00:00. Node was
`v22.23.5`, Linux ARM64. The external controller and container both exited 0.
Sixteen distinct PASS lines and one exact 16/16/0 receipt were observed; stderr
was empty. All six fixed input hashes remained unchanged.

## Boundary and cleanup observations

The independently inspected container used the pinned image digest, local Docker
socket, empty CLI configuration and clean host CLI environment. The container was
non-root, cap-drop ALL, no-new-privileges, network-none, readonly root and readonly
input bind, with the fixed process/memory/CPU limits. Same-PID preflight reported
39 checks true before loading the adapter: PID 1 alone; clean environment;
socket interfaces only loopback; the nine explicitly allowed default tunnel
interfaces had zero counters; IPv4 routes were empty and IPv6 routes only lo;
sentinel write returned EROFS; the one literal connection returned ENETUNREACH.

The raw preflight record's `product_loaded:false` is its before-load observation.
Subsequent PASS lines and the receipt establish that the adapter then loaded the
exact three JS files. The VM is a compatibility adapter, not an isolation claim.

Original step logs show one create, pre-start inspect, start, exited-state inspect,
cleanup inspect and rm, each returned 0. The owned CID was
`af3fd6c46e2b84af172325687fd2608d18ef56ee5c1982afa044afd76e172199`. Final inspect recorded
exited 0, not running/restarting/OOM-killed; rm returned 0. All step-log SHA256
values were independently matched to the original journal. No second independent
attempt, extra tests, configuration change or unrelated container operation ran.

## Coverage and preserved failures

The actual cases cover capability removal/fixed transport rules, invalid responses
and size limits, lost mutation reconciliation, hung fetch/body/cancel, late results,
one total deadline, and register/execute unknown-state retention after read-only
refresh. `RESULT.json` lists all sixteen case names. Deterministic shims exercise
fake fetch, timer and AbortController behavior; they do not wait 120 real seconds.

The first author attempt failed before product load because its original /proc
interface oracle rejected default tunnel entries. That failed run and cleanup are
preserved. The revised oracle adds bounded strict interface/counter and IPv4/IPv6
route observations while retaining socket-only-loopback, network-none and the
actual unreachable connection requirement. It did not silently turn the old run
into a pass. The earlier M5 owned-environment diagnostic also remains failed.

The source review additionally required fixing inherited Docker endpoint/environment
selection; the exact reviewed controller now pins the local socket, CLI binary,
empty configuration and clean environment. Previous source-only findings and the
Python wrapper's 9-to-16 expectation correction remain distinct from this run.

## Limits

This is an independent rerun of the prepared exact cases, not an independently
authored suite or a native browser journey. Real HTTP/DOM, native Unicode decoder,
browser cancellation, wall-clock deadline behavior and backend worker termination
are not validated. No host candidate import, provider, Darwin runner or native CLI
was executed. This result admits only this finite pure-JS test domain; it does not
remove M5/B1 blocks or prove nested namespace support, complete Lite or S15.

Public output is the unchanged safe test stdout/stderr. Private journals remain
private; `inputs.json` supplies their original hashes, and `RESULT.json` is an
explicit projection rather than a purported replacement raw journal.
