# Independent runtime result — fixed recorder and receipt contracts

**GO for this limited runtime**, exact source `188189f7a3ba8a7374774b4dc9dd5b2a2b84995d`. The non-author reviewer reconciled the successful author journal and all 40 raw streams, then ran the reserved independent slot exactly once. Tool session 30342 returned exit 0. No candidate was imported on the host.

Independent execution: **2026-12-07 02:22:40.667341–02:22:48.392878 UTC**; harness 5.587 seconds. **65/65 passed**: 20 recorder producer API methods using a fake daemon, 16 v2 contract methods and 29 v1 regressions. Failures, errors, skips, expected failures and unexpected successes: zero. Captured test stdout/stderr and failure traces were empty.

All **47 preflight checks** passed. All **118 dependency files** and distribution versions matched the pinned cached contract, and all **19 staged inputs** remained unchanged. Actual runtime was Python 3.12.3, Linux aarch64, UID/GID 65534 and PID 1. Exact module-origin checks passed. Actual assigned network addresses were only loopback, the literal denial probe returned ENETUNREACH, and only the reviewed temporary mounts were writable.

Original Docker inspect bytes confirm a nonroot read-only test container, network none, no host mounts/volumes/ports, dropped capabilities, 1 CPU, 512 MiB memory/swap and 64 PIDs. Three seed observations confirm it never started. Original test and seed containers were stopped and removed; owned derived-image removal returned zero. All 20 CLI steps returned with no client cleanup errors, and all 40 stdout/stderr hashes matched. Inner temporary/child cleanup and outer cleanup both passed.

The original `0003bbb` author batch remains **FAIL: 64/65, one fixture PermissionError**. Its raw logs and identities are preserved. The corrected test only replaces its owned temporary immutable checker before the unchanged rejection assertions; it does not change product code, permissions or runtime policy. The original unused independent slot was not used.

This run exercised real producer/aggregation/Gate APIs against **synthetic recorder/container records**. Outer Docker isolation and owned Git fixture calls were real; candidate recorder Docker calls, actual recorder CLI, checker canaries and per-case execution containers were not run. Temporary synthetic fixtures were cleaned and were not exported; the retained evidence is the complete bounded outcome/log record, not a new replayable fixture archive. This does not admit the future protected T/receipt execution domain, validate live Store authorization, restart the website, or close Alpha/S15.

The exact controller is `1c1a5f25d9e5256dee930fb1d1ca034f81a2d4ff454ebf14d1253cfe0001af44`; input manifest is `401b9c45b0d9ec1cbdd50f45311c4944600224fd6bca729442561bffe06d4fd5`. Full method outcomes, runtime observations, input/dependency pins and original log hashes accompany this report. Account-home path substitutions are recorded in the raw/public hash mapping.
