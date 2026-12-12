# Fixed Linux synthetic runner and console chain

This package separates the [non-author SOURCE review](source/independent/REPORT.md) of exact `7b29053143dd470eb3aa09c785b3340a8d6e7ea2` from subsequent actual isolated runtime verification. The original 27 new methods were correctly NOT_RUN at source review; they are now included in the completed fixed suite below.

| Run | New Linux runner | New Linux console | Existing fault/preflight | Total | Preflight | Cleanup |
|---|---:|---:|---:|---:|---:|---|
| Author | 14/14 | 13/13 | 15/15 | 42/42 | 39 passed | Test/seed/derived image removed |
| Independent | 14/14 | 13/13 | 15/15 | 42/42 | 39 passed | Test/seed/derived image removed |

Both runs had zero failures/errors/skips/expected failures/unexpected successes. [Independent runtime report](runtime/independent/REPORT.md), [author result](runtime/author/RESULT.json) and raw attach logs preserve the actual case outcomes. Inner harness times were 9.623 and 9.369 seconds; these are not overall product performance claims. The independent run used the exact reserved slot once after author reconciliation.

## Delivered behavior and boundary

The explicit Linux dispatcher executes only a hash-pinned, non-forking synthetic file-writing helper inside the separately reviewed domain. The original Darwin dispatcher remains unchanged and does not automatically fall back. Tests exercise original Store operation/CAS/authorization receipts, fixed worker effects, submission/release/export and lost-response/unknown preservation. Submission/export still do not confer engineering acceptance. Fault-injection cases are labelled and are distinct from the positive real-child cases.

The [pre-execution review](runtime/reviews/PRE_EXECUTION_REVIEW.json) binds 62 input entries, including 58 exact Git source/dependency files. [Source bindings](candidate/source-binding.json), [suite contract](candidate/suite-contract.json) and [manifest](candidate/input-manifest.json) identify every input without duplicating all product code. The final [controller text](candidate/run-tests.py.txt) is an evidence artifact, not a portable instruction granting execution on another host.

The fixed cached image is `sha256:c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4`. Staging containers are never started; only fixed regular input data is locally committed. Actual test containers are nonroot, read-only, network-none, without host mounts/ports, and bounded to one CPU/512 MiB/64 PIDs/128 MiB tmpfs plus 64 MiB shared memory. The controller retains original nonce/identity journals and rejects incomplete tests or cleanup. A single literal unreachable-address negative network canary remains; no usable external connection, browser, SSH or provider is involved.

## Limits and evidence

This demonstrates the finite synthetic Linux execution chain and its tested recovery/refusal cases. It does not demonstrate a general CLI/provider adapter, physical Ubuntu deployment, a real browser application, automatic installation, official login, full Worker onboarding, Gate engineering acceptance or complete V4/Issue #15 delivery. The subsequent fixture-app source is not included here. All source-only, author, independent and prerequisite evidence layers retain their original scope.

`FILE-MANIFEST.json` binds public hashes, raw/private log hashes and fixed path redactions. Raw attach stdout/stderr are preserved byte-for-byte; sanitized journals only replace private local account paths. The .log files may match repository ignore rules and require explicit inclusion by the publishing Lead. No Git staging or commit was performed by the evidence assembler.
