# Independent review: generic Lite quality handoff

**GO, limited to exact `dcc896f3240c89f35d5237e17831695deb750ef2`.** Non-author verifier `/root/independent_issue15`; implementation author `/root/native_readiness`. No implementation changes, commits, GitHub writes, broker configuration changes or provider/native calls by the verifier.

## Actual execution

The candidate stage ran 9 original methods plus 6 independent methods and generated two actual synthetic Store/export chains, all in a fresh credentialless A01 sandbox. A second fresh A01 sandbox performed 9 Gate verifications. Both exit 0, pass 10 isolation canaries, and preserve all frozen source/dependency/control bytes. Exact Git-object source snapshots were used rather than the mutable shared checkout. The 112 dependencies match a prior frozen manifest. Counts and timestamps are in `SUMMARY.json`.

Each actual chain performed registration, explicit synthetic authorization, worker claim, workspace preparation, fixed child execution, submission, release, the reviewed document exporter, a separate real Git capsule and the new helper. Both exported non-WP-B identities at revision 4. `journeys/` preserves original request, before/after authority bytes, captured export, child receipt, helper inputs, Git command results, raw commit body, capsule subject/manifest, plan, trust, collector logs and observed evidence.

The host used stdlib orchestration only and executed **only** the existing independently pinned collector (`f4ad7874c7dc9415f4dc0d1d26f2d4d095b42ef7580b786152f0886452d9ab6f`). Before that execution it verified the immutable expected-output literal, fixed checker bytes, original export binding, unchanged authority, exact plan roots/identity/tests, helper pins and collector hash. Candidate modules were imported only inside A01. Each collector child used the existing separate Seatbelt policy; its canaries appear in the actual stderr logs.

| Evidence | Actual collector observation | Existing Gate |
|---|---|---|
| Correct independent expected bytes | One child, exit 0, passed=1 | passed |
| Altered artifact, unchanged independent oracle | One child, exit 0, failed=1 | failed: observed-check-failed |
| Required skipped check, explicit negative plan | No child PID/exit, skipped=1 | failed: required-skip and no-executed-checks |

Collector process exit 0 only means complete evidence collection; it does not make the altered output pass. The required-skip plan is a deliberate existing-Gate regression input, **not** helper output: the helper itself rejects required skips.

Six additional Gate negatives reject the wrong operator pin, unregistered run identity, unknown receipt, changed oracle plan, stale reviewed revision, and a forged passed status on the genuinely failed output. The last four use explicitly labelled in-memory corruption; protected actual artifacts remain unchanged. They do not claim a real interrupted execution.

## Independent review and probes

The helper detaches its inputs, checks independent binding/capsule/oracle pins, matches the oracle WP/revision to the pinned delivery, checks artifact and collector bytes, and delegates exact manifest/file-set/mode/Git tree/commit validation to the existing collector contract. It requires nonempty required unskipped tests and never executes, signs, changes authority or accepts a task. Independent probes confirm zero subprocess calls/file changes in the helper; reject oracle adaptation to wrong delivered bytes, stale/boolean identities, rehashed fake Git identities and mode drift, empty/skipped/unknown/invalid expected checks, and duplicate/nonfinite inputs. Caller mutation after return does not alter the plan.

**Trust boundary:** the four `reviewed` hashes are controller-supplied inputs. Computing hashes of candidate inputs is not approval, reviewer authentication or a freshness check. The controller must independently establish provenance, correct current identity and immutable OS protection. This test's oracle expected bytes were specified by the verifier in a frozen host input before candidate execution, independently of delivered content. Fixture WP/revision comes from the actual export; synthetic capsule/binding pins are checked by host orchestration before fixed collection. No production signature or Owner authorization is invented.

The helper's repeated reads remain cooperative observations, not a writer seal. Native CLI execution admission, stopping all actual writers, supplier calls, Store engineering acceptance/signoff, the next CLI task and complete V4 Lite delivery remain outside this GO.

## Natural pulse audit

`natural-pulse-audit/` independently verifies the exact d99e785 ledger bytes against the run and continuation, 153 comments read with zero pending, a ready quality-handoff task, queue delivery at 04:25:11 UTC and matching trusted-helper ACK at 04:28:14 UTC. The run explicitly records **thread busy after add; no start**. This supports recorded task-driven queue delivery/model ACK only, not idle start, completed development or accepted delivery. The child verifier observed the parent's ACK file; it did not ACK a notification absent from its own model input.

Public copies replace `<HOME>` and private session/client/queue identifiers; `FILE-MANIFEST.json` records both original raw and sanitized hashes. Hashes inside sanitized records refer to the original bytes, not rewritten copies. Full private evidence remains under `~/.codex/v4-project-lead/wp303-evidence/quality-handoff-independent-20261204/`.
