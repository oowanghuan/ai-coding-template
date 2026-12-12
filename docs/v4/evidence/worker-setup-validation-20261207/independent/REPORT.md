# Independent Worker setup runtime verification

**LIMITED RUNTIME GO** for product commit `47da35c9dfe0751b5789b435dbd2a78f25767e51`, controller `6fc578567f1467b8c59f0d8b50eca9ceb4a4e15e20cbe9ce1773e7655901ea9f` and input manifest `f1ca7e865dc102d56406c6204c4f20ef1db380c710d5eb6b86fb28907501afa4`. Reviewer/executor: `/root/independent_issue15`, non-author.

I first reconciled the author's successful R2 original journal and every raw log hash, the original R1 packaging failure and separate cleanup record. I then executed the reserved `independent` slot exactly once via the reviewed outside-repository controller. Tool chunk `3bf855` returned exit 0 with no output, wall time 2.176835209 seconds. The journal spans 2026-12-06 21:28:58.284282–21:29:00.443658 UTC; the inner harness took 0.138 seconds.

## Actual cases

All **19 original unit methods passed**, with 0 failures/errors/skips. These cover deterministic exact plans, version refusal, existing and unknown entries, dependency observations, unsupported platform/CLI, original operation preservation, receipt refusal, rehashed tampering, fixed-field validation, bounded/changed/unsafe sources, synthetic symlink/program metadata, malformed release/status, missing package database and CLI rendering. Exact case names/outcomes are in `RESULT.json`; no extra reviewer-authored adversarial methods are claimed.

Three separate real subprocess CLI smokes passed: `collect --json` exited 0; exact-version `plan` and missing-version `plan` each correctly exited 2 with blocked proposals. Actual observations were for a Linux/aarch64 container: architecture mismatch, unobserved bubblewrap package and unresolved python3 symlink were preserved; the missing-version command also retained its exact-version blocker. I independently recomputed canonical observation/plan hashes and proposal operation IDs from the original result JSON without importing product code on the host. These are **19 unit methods plus 3 CLI cases**, not 22 independent test methods or Ubuntu-host validation.

## Runtime and cleanup

Python 3.12.3, Docker client/server 29.10.1, Linux/aarch64, uid/gid 65534. All 39 preflight checks passed. Actual Docker inspection confirms network none, read-only root, no host bind/volume or published ports, dropped capabilities/NNP, one CPU, 512 MiB memory and equal memory-swap limit, 64 PIDs, 128 MiB noexec tmpfs and 64 MiB shared memory. Candidate attachment was bounded to 60 seconds; each CLI smoke to 10 seconds plus finite owned cleanup. The literal negative connection returned ENETUNREACH; this is not zero network attempts.

The staging container was observed created/PID0/zero StartedAt before/after commit and at cleanup; it never ran candidate code. The test container, staging container and original nonce-owned derived image all have successful removal receipts. Inner CLI process groups were gone, /proc returned to PID1, temporary paths matched their original set, and the frozen input hashes were unchanged. Read-only sentinel EACCES is corroborated by the actual read-only-root observation, not used alone to prove it.

Original R1 failed during image configuration checking because Docker Desktop added the exact `desktop.docker.io/ports.scheme=v2` label. It ran **0 candidate tests**. Its journal remains failed; its retained image was separately reconciled and removed. R2 adds only that exact label, an explicit separate author slot and explanatory text; it does not accept arbitrary labels.

## Limits

This validates the finite read-only observation/proposal slice within this exact container domain. It performs no software installation, login, Store registration, Worker task, provider/model/browser execution, SSH or host permission change. It does not establish physical Ubuntu compatibility, framework Linux runner support, one-stop onboarding, full V4 delivery or Issue #15 acceptance. All original source/hash/raw-log and tool-observation evidence remains retained; public raw attach output contains only bounded container/test projections.
