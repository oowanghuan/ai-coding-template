# Linux receipt contract — isolated runtime validation

The exact source `ac8ec7b0e99f862ca88eb6d326d072cc22796fe5` passed
**29/29 methods in both author and independent runs**, with no failures, errors
or skips. These are 29 methods checked twice, not 58 distinct tests. Both runs
passed 47 preflight conditions, checked 118 installed dependency-file hashes,
preserved all 16 frozen inputs and confirmed inner and outer cleanup.

| Original once-only slot | Actual UTC interval | Controller exit |
| --- | --- | --- |
| Author | 2026-12-07 01:01:41.515311–01:01:47.233358 | 0 |
| Independent | 2026-12-07 01:02:44.268971–01:02:50.382930 | 0 |

## What actually ran

The tests built owned temporary Git capsules and exercised the actual Linux
handoff, receipt collector and Gate code. They checked complete one/two-case
synthetic transcripts, independent-oracle mismatch and nonzero exits, original
intent preservation, malformed or transplanted records, log/pin changes,
missing stop/cleanup evidence, forged summaries and changes during verification.
Darwin regression checks cover its unchanged schema definitions and rejection
of Linux input by its existing entry; this is not a Darwin execution rerun.

The Docker-shaped case records, test controller/recorder/review files and trust
pins were deliberately fabricated fixtures. No product checker, external
recorder or real per-case container ran. A synthetic Gate `passed` result does
not establish authentic recorder provenance, current Store authority or
engineering acceptance. Actual Git fixtures were validated by the test
assertions and then cleaned; they are not permanent user-delivery artifacts.

## Exact execution boundary

- Controller: `a5215638dbe4fa37368e69f69f91607c155a6d6d16bd5a2c9db5bd3f78c9f8ae`.
- Manifest: `420a86df85f1e4d24b1ad11abcd7cacfe50644eb965cb1e93f24d04ee719e039`.
- Eleven exact Git source/dependency/schema files and five fixed control inputs;
  [SOURCE_BINDING.json](control/SOURCE_BINDING.json) and
  [suite-contract.json](inputs/suite-contract.json) bind the complete set.
- Cached image `sha256:c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4`.
  Six original cached wheels supply 112 payload hashes plus six METADATA hashes.
  Preflight checked installed bytes/versions before candidate import; the harness
  additionally checked loaded module origins. No installation or image pull.
- Network none, read-only rootfs, UID/GID 65534, dropped capabilities,
  no-new-privileges, no host mounts/volumes/sockets/ports or credentials;
  1 CPU, 512 MiB memory/swap, 64 PIDs, 128 MiB tmpfs and 64 MiB shm.
- The existing controller copied inputs into a never-started seed, verified the
  local derived image and exact test container before start, and retained its
  original 180-second attach limit. Original seed/container/derived-image
  removal and absence observations were preserved. No retry used another ID.

The preflight's fixed literal network-denial observation is separate from the
unexecuted product checker canary. An outer test container does not establish
the prospective protected T/receipt/per-case tmpfs layout.

## Evidence and successor

The author and independent journals, actual tool completion observations, all
80 original Docker output streams, preexecution review, control diff and
dependency provenance are retained. Public copies redact the local account
path; [FILE-MANIFEST.json](FILE-MANIFEST.json) records raw and public hashes.
Product sources are referenced by exact Git blobs rather than copied again.
Preparation manifests retain their historical zero-execution status; the
later journals and this report record actual runtime results.

The [independent report](independent/REPORT.md) limits acceptance to this exact
synthetic contract package. No website restart, original-volume access, provider,
SSH, model session, Store signing or acceptance occurred.

The next bounded source slice is the fixed external recorder. It must avoid
the image/complete-plan hash cycle by explicitly distinguishing the protected
write-denial placeholder from the real external plan, and address short cases
that finish before a running snapshot can be observed. A versioned
created-before-start configuration observation must retain its actual phase,
original CID and terminal comparison; it cannot masquerade as a running record.
Real recorder protection and checker canaries still require exact later runtime
review and observation. Whole V4 and S15 remain incomplete.
