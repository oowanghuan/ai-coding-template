# Independent Linux fixed synthetic runtime verification

**LIMITED RUNTIME GO** for product commit `7b29053143dd470eb3aa09c785b3340a8d6e7ea2`, controller `c6b480252dea90ceae4374c65b3d2f28d660ca052d5e7c26f838ac2b935001ce` and manifest `2beb173c6c00eac922c34b9d59051047077bd7a4b60072feae0da2ecb2c755d3`. Reviewer/executor: `/root/independent_issue15`, non-author.

Before execution I compared all 62 frozen inputs, including 58 exact Git objects and recomputed blob IDs, reviewed the full harness and incremental controller/domain, and reconciled the author's actual raw logs and receipt. I then executed the reserved independent slot **once**, without source/input changes. Tool session 35306/chunks d84b39 and 4d6c3a returned exit 0. The original journal spans 2026-12-06 21:50:18.380032–21:50:29.425807 UTC; the inner harness took 9.369 seconds.

## Actual result

All **42 methods passed**: 14 new Linux runner cases, 13 new Linux console integration cases and 15 existing execution preflight/fault cases. Failures, errors, skips, expected failures and unexpected successes were all 0. The exact names and original per-case outcomes are in `RESULT.json` and `receipt.json`. Captured test stdout/stderr were empty and no failure traceback was emitted. Author execution also passed 42/42, with 9.623 seconds inner harness time; that prior result was independently reconciled before this run.

The new real-process cases exercise the pinned, non-forking helper through original Store/Git credentials and receipts; exact replay without a second spawn; bounded stdin/timeout; revocation and cleanup; and the original registration/grant → claim → prepare → run → submit → release → delivery-export chain. Other cases explicitly inject response loss, corrupted markers, ambiguous spawn or stop observations and assert preservation/refusal. They do not fake a successful provider. `fixture_actual_execution` is derived from the unmocked fixed-child case passing, not a second OS-level execution monitor. Fixture Store/artifact assertions occur inside the tests; this package does not publish independent permanent snapshots of every temporary worktree.

## Environment and cleanup

The preflight returned 39 passing checks on Linux/aarch64, Python 3.12.3, uid/gid 65534. Actual Docker inspect recorded read-only root, network none, no host bind/volume or published port, capabilities dropped and no-new-privileges, one CPU, 512 MiB memory with equal memory-swap bound, 64 PIDs, 128 MiB noexec temporary storage and 64 MiB shared memory. Candidate attachment was limited to 180 seconds; the fixed runner retains its own bounded timeout and owned-group cleanup. The one literal negative-connect canary was rejected; this is not a claim of zero network attempts.

The original nonce-owned staging container remained created/PID0/zero StartedAt at all four checked observations and was never executed. Every one of the 20 Docker steps returned 0 with no client cleanup errors; original stdout/stderr hashes match the journal. Frozen input bytes were unchanged, temporary fixture cleanup passed and the final /proc observation contained only PID1 after owned-child reaping. Test container, seed and owned derived image each have successful removal receipts. No unknown operation or automatic retry remains in this attempt.

## Scope

The result advances the fixed synthetic Linux Store/console chain; it is not a generic model/provider Worker, real Ubuntu-host deployment or safety claim for arbitrary processes. It does not execute an HTTP/browser user journey, installation/login/registration workflow or engineering Gate acceptance. It does not cure the historical M5/B1 failures or demonstrate arbitrary all-writers fencing, complete V4 Lite delivery or Issue #15 acceptance. The later `console_fixture_app` changes are outside this source manifest and run. Original source-only reports remain dated evidence of NOT_RUN before these actual executions.
