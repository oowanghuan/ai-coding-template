# Fixed Linux recorder API and receipt contract validation

The corrected exact package passed **65/65 methods in both author and independent
runs**, with zero failures, errors or skips. Source `188189f7a3ba8a7374774b4dc9dd5b2a2b84995d`
changes one test fixture from `0003bbb43519a8c466fe8e01c68bbf436e7aa3ed`; product
implementation is unchanged. The same 65 methods were run twice, not 130 distinct
tests. [Results](corrected/RESULTS.json) · [Independent report](corrected/independent-final/REPORT.md).

## Original failure and bounded correction

The first reviewed package ran at 02:15:34–41 UTC and finished **64/65, one error**.
Its negative test tried to overwrite an immutable owned temporary checker before
reaching the intended refusal assertion. The original traceback, 40 raw streams,
operation identities, input hashes and cleanup remain in [initial](initial/README.md).
The original independent slot was unused. No unknown step remained.

The [test-only fix](corrected/TEST_FIX.diff.txt) replaces that fixed owned temporary
file before constructing the invalid checker. It retains the same bad bytes,
re-pinned manifest, refusal and zero-daemon-call assertions; it changes no product
logic or permissions. Independent source and revised package reviews preceded
the corrected runs. [Revision provenance](corrected/REVISION_FROM_FAILED.json)
binds the new package to the original failed journal; the old failure was neither
overwritten nor reclassified.

## Actual observations

Author: 02:21:21.609703–02:21:30.309695 UTC. Independent:
02:22:40.667341–02:22:48.392878 UTC. Each run passed 47 actual preflight checks,
verified 118 files from the six unchanged cached dependency distributions, kept
all 19 frozen inputs unchanged and confirmed inner and outer cleanup. Raw
container configuration, stopped states and removal results are retained.

The test domain uses the original cached image, network none, UID/GID65534,
read-only root, no host mounts/volumes/socket/ports, cap-drop ALL,
no-new-privileges, one CPU, 512MiB memory/swap, 64 PIDs and a 128MiB noexec tmpfs.
No image pull or installation occurred. The outer test container and owned Git
fixture commands were real. The 20 recorder methods used actual producer APIs
with a fake daemon/capture boundary; 16 v2 and 29 v1 methods used actual
handoff/collector/Gate APIs on synthetic records. The direct capture regression
mocked process/selector/read operations.

These observations do **not** execute the external recorder CLI, product checker
or per-case container. They do not prove protected T/receipt ownership, actual
placeholder-write/link/unlink/network canaries, current Store authority,
engineering acceptance, Ubuntu native execution or complete Lite/S15.

## Evidence and continuation

The original and revised [pre-execution reviews](corrected/independent-review/REPORT.md),
frozen controls, exact method sets, source bindings and raw logs are retained.
Private/public copy maps record original and published hashes; public copies
redact only the account-home spelling. Binary packaging archives remain private.
Historical SOURCE `NOT_RUN` reports are dated observations, not current results.

The [02:10 scheduled pulse](pulse/README.md) selected this existing task on239
unchanged comments; original model receipt was ACKed. Its queued broker result
remains distinct from explicit start acceptance. No new Owner grant is inferred.

Next is a bounded exact external recorder/canary-domain package preparation,
including the real plan's absolute-path binding in isolated collector/Gate
postprocessing and original seed/image reconciliation. That preparation is not
permission to execute the real case before its separate exact boundary review.
