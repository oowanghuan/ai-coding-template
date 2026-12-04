# Independent review: Lite document delivery capture

**GO, limited to exact `9c10b0296610a7bb12e601c0139e5dbf4cb54756` and the existing cooperative synthetic-document capture contract.** Reviewer `/root/independent_issue15` did not author or change the implementation; author `/root/native_readiness`.

## Execution

A fresh credentialless A01 sandbox ran the original 8 methods and 12 independently designed methods: all pass, zero skips, subprocess exit 0. Ten canaries passed. Seventy-six source inputs were extracted from exact Git objects, not the shared mutable checkout; 112 dependencies matched a previous frozen manifest. Source inputs, dependencies and controls remained unchanged. Host work used stdlib only; candidate imports occurred exclusively inside sandbox. No real provider/native IPC/container calls, credentials, live configuration changes, commits or publication by this verifier.

The original end-to-end test ran real Git/Store operations and a fixed synthetic child, exported through the CLI, and fed captured bytes/binding into the existing `make_quality_subject` Git capsule. It checked original authority bytes unchanged, `engineering_accepted=false`, and capsule artifact/binding/manifest hashes. `journey/` retains request, authority, exported object, child/CLI evidence and capsule metadata. This demonstrates contract compatibility, not an independent Gate verdict.

## Independent probes

1. Three repeated exports preserve exact authority bytes and false acceptance.
2. Duplicate submit receipt and recomputed receipt hashes with non-owner provenance are refused.
3. Seven changed-grant/stale-fence/malformed-PID variants are refused.
4. Receipt ordering, pending status and future revision are refused.
5. Duplicate-key and nonfinite authority JSON are refused without exporter writes.
6. CLI rejects NaN, Infinity, -Infinity and a hardlinked input request, without successful output.
7. Hardlinked and symlinked authority files are refused.
8. FIFO, oversized file and traversal are refused.
9. An in-place artifact edit between descriptor stats is detected.
10. An authority change following the last artifact read is detected and preserved.
11. A grant expired at first binding check cannot export.
12. A deliberate edit after the last artifact observation demonstrates the cooperative-capture limit below.

## Review and limit

The exporter binds each caller-supplied original request to committed Store receipt intent, owner provenance, ordered revisions, current document definition/grant, released Assignment, fencing token, finished synthetic workspace and unique non-accepted submission. It rejects unknown execution, out-of-scope artifacts and inconsistent current state. Descriptor-relative no-follow reads reject symlink ancestors, hardlinks, nonregular/oversized files and edits during observed reads. Repeated file/state checks and a final expiry check reduce observation races without claiming atomicity.

**Observed limit:** when the independent probe changes the live artifact immediately after its final descriptor read, export returns the correct original submitted bytes while the live file now differs. That test passes because the documented output is a cooperative captured byte value, not proof the live filesystem is sealed at return. The independent collector must freeze the returned bytes and binding in its trusted capsule; current writers require separate reconciliation. This GO must not be used as a native execution-domain stop certificate.

No acceptance, signature, execution authority or budget is created. Real CLI execution, supplier/resource admission, independent oracle/Gate acceptance and full V4 Lite delivery remain outside this slice. Receipt hashes alone do not authenticate an OS caller.

UTC times and exact hashes appear in `SUMMARY.json`; full raw method logs and independently executed probes are included. `<HOME>` replaces the private home path in public copies; `FILE-MANIFEST.json` contains original raw and sanitized hashes. Private root: `~/.codex/v4-project-lead/wp303-evidence/lite-delivery-independent-20261204/`.
