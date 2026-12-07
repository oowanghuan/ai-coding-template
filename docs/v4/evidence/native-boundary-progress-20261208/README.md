# Native boundary progress and original failure preservation

This continues WP-303 on the original product state. The complete native website,
first engineering delivery, Lite/S15 and issue 15 remain incomplete.

## Actual Ubuntu results

The corrected fixed CLI containment probe produced all 20 required observations.
Its original child cgroup was observed empty and removed, the owned child was
reaped, the peer removed, the writer marker stable after stop, and the enclosing
unit absent. This used a fixed local Responses fixture, with zero live provider
calls. It is **not a successful complete CLI conversation or production admission**.
The controller deliberately stopped the task after observing the probe and marker;
the second Responses request never arrived. The original `ProtocolRejected`
cancellation and unknown mock outcome remain in the same run's raw evidence.
The source probe also deliberately slept 35 seconds and returned 3 while its
writer inherited stdio. A separately reviewed normal-completion correction is
needed before claiming a complete request/tool/result conversation.

The preceding diagnostic remained 18/20: an AF_INET socket creation returned
EPERM before any connect attempt, and only the optional SHLVL value mismatched.
The revised probe explicitly distinguishes socket-creation denial from actual
connect denial; it never calls the former a successful connect-denial test.
SHLVL accepts only optional ASCII 0–9. All other 17 fixed values, four dynamic
shapes and the variable allowlist remain fixed. Host permissions did not change.
Original failed scopes, raw bytes and consumed windows remain preserved.

The original ABI attempt established and stopped its namespace but returned an
inner ValueError before the preflight record. Its exact first failing check is
unknown. Source review found an unconditional mismatch: bwrap sets PWD after
chdir, while the old check admitted only three environment variables.
The explicit correction accepts only PWD=/ and adds fixed diagnostic stages.
Its actual Ubuntu run loaded the projected CPython 3.14 rpds extension, verified
module origins, and passed positive and negative schema checks. Original init
PID 17145/start 9479226 was released, exited 0, reaped and observed absent;
streams reached EOF, inputs were unchanged, cleanup had no errors. All 4,015
runtime entries/504,423,595 bytes matched the original inventory.
This is dependency compatibility evidence, **not HTTP, Store initialization,
task authorization or website delivery**. Both ABI histories remain bound.

## Scoped validation

| Slice | Actual observations | Limits |
|---|---|---|
| Single-layer checker product | 80 methods in each author/independent run | Original R1 78 pass/1 failure/1 error retained; test-fixture correction only. Real case/canary still pending. |
| Predicate diagnostics | 32 methods in each corrected run | Original 32 method passes plus outside harness failure retained. |
| Network/environment criterion | 40 methods in each run | Eight new cases plus 32 selected regressions; counts overlap prior suites. |
| Installation composition | Seven methods in each run | Mount/input/guard helpers only. |
| PWD correction | Original author eight methods pass; corrected independent eight pass | Original author outer controller exited 2 due to a stale seven-case cardinality check. No author rerun or erased failure. |
| New checker canary fixture | Five view tests and one owned synthetic capture; original 40 files independently checked | Subject was written as data, never executed; not native task acceptance. |

The isolated validations retain their exact cached image, 47 observed preflight
checks, 118 dependency pins, readonly/nonroot/network-none boundary and original
cleanup records. Independent runs do not double the unique case count. Raw
result streams and journals are included here; the remaining original step
streams stay in the established private evidence directories and are identified
by journal hashes. `PUBLIC-PROJECTION.json` maps original to public bytes.

Continue the same original installation through prepare/apply/materialize/
resources, the single-layer checker real cases, and the CLI normal-completion
path. No new Owner decision, renewed task grant, main merge or release is implied.
