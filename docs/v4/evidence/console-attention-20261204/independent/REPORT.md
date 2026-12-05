# Independent console attention review

Reviewer: `/root/independent_issue15`, not implementation author. Exact product source: `c17928870b1ca62d9bd311c1cbac61bbb8014bb6`, baseline `153579fec986e02f23a6c2f581cf8901094ecf69`. Twelve app/test input blobs (including two unchanged dependencies) match the author's preserved input hashes. Ten files changed. See `SOURCE_BINDING.json`.

**Source-only GO; functional acceptance BLOCKED; current execution boundary REVISE.** No new product JavaScript, product Python test, JSC command, or independent behavioral probe was executed in these independent runs. No claim of deployment, complete UI, real browser, human expert review, native provider admission, or V4 acceptance.

## Static review

The baseline already labeled available as a snapshot observation requiring admission recheck. The new change improves direct location of attention items and distinguishes missing/malformed information from false/zero/empty observations.

- The attention panel derives project pause, budget and consistency facts; worker status/authentication/authorization/quota facts; task blockers; and checkpoint unknown-operation observations from one read-only projection. It does not compute runnable tasks, grant authority, evaluate expiry, or execute next actions.
- Missing/malformed pause, budget, consistency, blocker and unknown-operation values remain unknown. Empty records explicitly do not prove dispatchability or absence of blockers. Original status counters remain scoped to worker status.
- Unknown-operation payloads, arbitrary blocker-object fields, authentication identity/credential references, and controller diagnostic strings are excluded from the new display projection. Known protocol blocker strings use textContent, never HTML insertion.
- New attention rendering caps sources at 50 and task blocker details at 20, preserving original counts and visible truncation explanations. The existing 5,000-row validation and 2 MiB file-import boundary remain. This is static code inspection, not a performance benchmark.
- Attention buttons open existing read-only worker/task/checkpoint details. Replacement uses the same view for summaries and details; invalid input retains the previous view; clear removes attention content and increments the existing generation fence.
- Tests retain the original interaction suite and add attention checks plus a synthetic actual Store.inspect fixture. These tests were reviewed as source but were not executed successfully in this work item.

No blocking product-source defect was found within this finite read-only attention scope. Full UI workflow wiring, scheduling, authority operations, real providers, browser rendering, keyboard/screen-reader behavior, and production data are outside this conclusion.

## Actual runtime evidence

| Run | Actual observation | Product/engine execution |
|---|---|---|
| Author `run-41nhwl8q` | Nine original canaries passed; obsolete `-ld_classic` ignored; modern linker UnsafeHeaderWriter alignment assertion; build exit 2, outer exit 4 | No product JS |
| Author `run-myvemfuy` | One independently pre-reviewed `-no_adhoc_codesign` parameter experiment; same assertion; build exit 2, outer exit 4 | No product JS |
| Independent `jsc-control-_v_b_59v` | Nine original canaries true; extra basic-process-info denial assertion false; outer exit 3 | JSC 0, product 0 |
| Independent `jsc-control-i3k41mpb` | Diagnostic-only addition: proc_pidinfo(parent, flavor 3) returned 136, errno 0; outer exit 3 | JSC 0, product 0 |
| Independent `jsc-control-3o16jkkb` | Exact original environment oracle failed: host positive and A01 negative both returned rc 0, errno 0, public marker visible for the same owned synthetic PID | JSC 0, product 0 |

The first basic-information assertion was broader than the original contract. Architecture §13 and quality CONTRACT require protecting host process **environment**, not making every basic BSD metadata API opaque. That initial interpretation was corrected explicitly; its two failed records were preserved, never reclassified as passed.

The subsequent probe used the historical quality-governance method: `sysctl(CTL_KERN=1, KERN_PROCARGS2=49, owned PID)` with declared ctypes argument/result types. The host created one clean-environment Python sleep process containing only a harmless public marker. A host positive control established the marker was readable and the target alive. The A01 control queried precisely that same PID. It obtained the marker, so the environment-isolation canary correctly failed. No unrelated process environment or actual credential was queried.

The owned process remained alive through the control (`previous_exit: null`), was terminated, and its actual exit `-15` and `alive_after: false` were recorded. Frozen inputs and the system JSC binary were unchanged. System JSC SHA256: `cbf505bc4138b5350dcaba65f47b551054d256931f5fbb38f7a729f1b8faee73`; it was hashed but never launched. Each independent control retained the same original sandbox profile template, empty candidate anchor, clean environment, and 112 hash-verified dependencies. No policy or permission relaxation occurred.

This is an actual failure of the tested current M5 environment boundary, not a UI assertion failure and not proof that real credentials were exposed. Candidate execution using this boundary was stopped. Trusted broker operation and historical evidence were not modified by this reviewer. Historical scoped conclusions remain attached to their original inputs; these observations cannot establish their equivalence to the present machine.

## Prepared but NOT RUN

`harness.py.txt` is an unexecuted product-test scaffold, not an admitted launcher; its broader basic-info assertion has not been silently replaced.

Nine independent groups in `independent-checks.js`: immutable input and zero-record non-authority; malformed boolean/budget matrix; 5,000/5,001 rows and 50-source/20-blocker caps; missing/malformed checkpoint operation count; nested sensitive-field exclusion; literal markup and all attention-link identities; invalid replacement retains coherent prior source; snapshot replacement/clear racing a late import; oversize rejection and zero network/storage calls. These are planned mockDOM probes, not passed tests.

The original product methods, 25 existing JS checks, 12 author attention checks, actual synthetic Store projection, and these nine independent groups require a newly proven execution boundary and independently pinned runtime before functional acceptance. JSC compatibility-layer work did not begin. No further linker experiments, candidate runs, or policy changes were made after the environment counterexample.

`manifest.json` links sanitized public artifacts to raw SHA256 values. Raw machine-path provenance is retained privately in `PUBLIC_RAW_MANIFEST.json`. The publication contains input manifests and finite logs/control scripts, not credential data or a duplicated dependency/source tree.
