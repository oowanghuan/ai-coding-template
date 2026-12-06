# Worker setup: bounded observation/plan validation

Product source: **`47da35c9dfe0751b5789b435dbd2a78f25767e51`**. This finite validation now has actual author and non-author results; the earlier source-only report correctly remains historical evidence of 19 tests NOT_RUN at that time.

| Run | Unit methods | Actual CLI cases | Preflight | Cleanup |
|---|---:|---:|---:|---|
| Original author R1 | 0 executed | 0 executed | Candidate not loaded | Seed removed; retained image resolved by separate cleanup |
| Author R2 | 19/19 | 3/3 | 39 passed | Test, never-started seed and owned derived image removed |
| Independent | 19/19 | 3/3 | 39 passed | Test, never-started seed and owned derived image removed |

Author harness time was 0.126 seconds; independent harness time was 0.138 seconds. These are inner harness timings, not total container orchestration or product performance promises. The [independent report](independent/REPORT.md) includes the actual tool receipt, exact cases, runtime details and limitations. [Author results](author/RESULT.json) and both raw attach outputs retain the original observed outcomes. No new tests or model jobs were run while assembling this evidence.

## What was actually checked

The 19 original methods cover fixed metadata reads, malformed/unknown/missing distinctions, deterministic exact proposals, preserved existing entries, changed observations, original operation/receipt refusal and bounded CLI rendering. Three additional real subprocess CLI cases exercised collect JSON, exact-version plan JSON and missing-version plan JSON. These are 19 methods plus 3 CLI cases, not 22 independently designed methods. Both plan commands correctly returned blocked/exit 2 in the ARM container; missing/unresolved dependencies were preserved. An expected refusal is a passing test of that refusal, not successful installation.

The runtime was Linux/aarch64, Python 3.12.3, Docker client/server 29.10.1, uid/gid 65534. Actual boundaries included read-only root, network none, zero host bind/volume mounts or published ports, no capabilities/NNP, one CPU, 512 MiB memory, 64 PIDs, 128 MiB noexec temporary storage and 64 MiB shared memory. A single literal unreachable-address connection served as a negative canary; no DNS or usable external network was provided.

Fixed input bytes were copied as regular files into a **never-started staging container** and committed locally without RUN/build/pull. Exact base layers/configuration and unique original nonce labels bound the derived image. Only the separate bounded read-only test container ran candidate code. Each run retained original IDs/intents, before/after hashes, raw results and cleanup evidence; unknown effects were not replaced by retries under a new identity.

## Packaging failure and exact inputs

[Original R1 failure and cleanup](failure-r1/README.md) preserve the real initial configuration mismatch and separately reconciled image deletion. [Pre-execution reviews](reviews/PRE_EXECUTION_REVIEW.json), [cleanup review](reviews/AUTHOR_R1_CLEANUP_REVIEW.json) and [R2 incremental review](reviews/AUTHOR_R2_PRE_EXECUTION_REVIEW.json) bind each decision to exact inputs. The final controller SHA256 is `6fc578567f1467b8c59f0d8b50eca9ceb4a4e15e20cbe9ce1773e7655901ea9f`; the manifest is `f1ca7e865dc102d56406c6204c4f20ef1db380c710d5eb6b86fb28907501afa4`.

The [controller source](candidate/run-tests.py.txt) is evidence, not an executable instruction for a new machine. [Input manifest](candidate/input-manifest.json) and [exact source Git references](candidate/source-git-refs.json) reproduce the frozen three product/test files and fixed harness/preflight/sentinel. Public copies omit private account paths; `FILE-MANIFEST.json` binds raw hashes, public hashes and transformations. Existing [readiness](readiness/REPORT.md) and [pulse observations](pulse-observation/REPORT.md) retain their separate original scope.

## Limits

This is a limited runtime GO for read-only inventory and pure plan/reconciliation data. It does not implement a durable installation journal, installer, official login, Store/Worker registration, Linux framework runner or a first assigned task. Container facts are not observations of the physical Ubuntu node. No provider/model/browser execution, SSH, image pull or host permission change occurred in these validations. Full one-stop onboarding, V4 delivery and Issue #15 acceptance remain outside this result.
