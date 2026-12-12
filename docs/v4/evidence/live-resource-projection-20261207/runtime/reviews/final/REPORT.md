# Independent live resource runtime result

**GO, limited to the exact reviewed container tests.** Non-author reviewer `independent reviewer` executed one `independent-r2` attempt after reconciling the original author result. The actual tool returned exit 0 (session 8833; chunks d39387 / 6c0396). Execution ran **2026-12-06T23:07:40.156619Z–23:07:47.699100Z**.

| Check | Independent observed result |
|---|---|
| Resource Python methods | 10 passed |
| Proxy / hosting-contract methods | 21 passed; fake-I/O / contract scope |
| New deterministic JS checks | 12 passed |
| Existing deterministic JS checks | 25 passed |
| Native browser journeys | 2 passed |
| Same-project resource observations | 5, including minimum Store revisions 1, 2 and 11 |
| Container preflight | 39 checks passed |

Actual JavaScript runtime was pinned **Node v24.22.1, Linux arm64**; the old test's QuickJS literal is historical, not the execution engine. Chromium **156.0.8078.4** ran real DOM/native fetch against the original assembled product inside the isolated container. Its inner sandbox was explicitly disabled; the separately reviewed Docker boundary supplied isolation. Deterministic JS races are not real-browser network-delay tests.

Both native journeys preserved the original project identity. Registration and actual fixed Linux execution became visible through live resource reads; missing runtime stayed unknown with zero records shown available. Native demo/import choices survived read actions and explicit live refresh restored the bound project. Actual Store revision 11, the original Linux run marker/exit zero, one unaccepted delivery and all **23 original files** were independently decoded, rehashed and found byte-identical across completed/restarted evidence. This is not independent engineering acceptance: the quality view continued to report unverified records.

All 79 frozen inputs remained unchanged; 40 original log hashes and the bounded PNG hash were independently checked. The page-only screenshot was visually inspected by this model, not a human design panel. Two browser instances, two application contexts and two owned service threads closed; actual test/never-started seed containers and their owned derived image were removed. Original cgroup observations recorded no memory or PID-limit events. Raw logs, original synthetic file bytes, source pins, exact case names and actual tool observation are included with raw/public hashes.

The first author attempt remains a failure: 31 Python methods passed but Node rejected `--no-expose-wasm` before JS or browser execution (exit 9). R2 removed only that unsupported flag while retaining `--jitless`, the pinned binary, all assertions and Docker limits. No independent retry was needed.

Scope remains cached-image, non-root, read-only root, network-none, no host mounts or published ports, 1 CPU / 512 MiB / 256 PIDs / 128 MiB tmp / 64 MiB shared memory, 180-second attach and 4 MiB output bounds. The new host proxy was tested through fake-I/O methods, while native browser requests used the container ConsoleServer directly. This result does **not** establish deployed host-proxy integration, upgrade the current service, exercise a provider, complete a general worker admission, or close V4/#15 full delivery. Any original-volume service upgrade needs its own exact review.
