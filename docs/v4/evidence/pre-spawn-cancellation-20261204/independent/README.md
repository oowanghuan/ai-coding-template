# Independent review: durable pre-spawn cancellation recovery

**GO, limited to exact `734be77eed7aabc3dc270a5f78392e9e91b341e4` and the empty never-spawned execution domain.** Reviewer `/root/independent_issue15` did not author or change the implementation. The implementation author was `/root/wp302_recovery`.

## Executed evidence

- Full adapter suite: 218 methods plus 8 independent probes; all pass, zero skips, subprocess exit 0.
- Final focused suite: 8 cancellation methods plus 9 independent probes; all pass, zero skips, subprocess exit 0. The 8 focused methods are included in the full 218; probe counts are overlapping, not additive.
- Each invocation used a fresh credentialless `sandbox-exec`, 10 passing isolation canaries, 65 exact Git-object source inputs, and 112 dependencies verified against an existing frozen manifest. All frozen bytes and Git-object input hashes remained unchanged.
- Candidate imports occurred only inside the sandbox. No real provider, native IPC or container was invoked; no credential reads, implementation writes, configuration changes, Git commits or publishing by the verifier.
- `probe-observations.json` records actual assertions/counts, including zero task-spawn calls for cancellation and no-rearm probes, zero observer calls for declared external effects/additional unknowns, old token 1 → new token 2, restored tracked/untracked bytes and exactly one logical delivery. Fixture Python/Git subprocesses in the full test suite are distinct from real provider calls.

## Independent review

The executor writes the cancellation certificate only after reserving the launch and before entering its first task `Popen`, when the second authority check fails. A missing/failed certificate write leaves the original launch unknown. The observer checks the protected record against original binding, invocation, intent and authority, rejects legacy/attempted/tampered/stale evidence, and requires exactly one overlapping irreversible launch reservation. It does not clear the reservation or renew authority. The surrounding recovery controller requires original preservation/fencing, no declared external effects, exactly the original unknown operation, and stable repeated observation before commit.

Independent adversarial probes cover durable write followed by lost response; retry from a fresh executor/journal without rearming; declared external effects and unrelated unknowns rejected before observation; failed state commit with safe original-operation retry; receipt mutation between observations; duplicate operation identity rejection; unrelated non-overlapping reservation retention; and cancellation → preservation → higher fencing token → actual file restoration → idempotent submission. The original unknown checkpoint survives recovery; engineering acceptance stays false.

## Retained failed test construction

`independent-fixture-failure/` preserves an unsuccessful ninth-probe run. That probe expected dirty/untracked bytes without creating them; the implementation correctly restored its input baseline. The verifier corrected only probe setup to create those declared-path fixture inputs before preservation. `targeted-final/` preserves the corrected successful run. No failure was erased and no candidate implementation changed.

## Boundaries

This is not an OS process-domain observer and cannot release legacy unknowns or any invocation whose `Popen` was attempted. The protected journal and shared reservation are trust assumptions that the real launcher must enforce outside candidate write access. The observer remains explicitly wired; it confers no new execution authority. Real CLI execution-domain stop, unknown external effects reconciliation, multi-machine/cloud operation and complete V4 Lite acceptance remain separate work.

Raw private run locations, UTC timestamps and exact hashes are in `SUMMARY.json`; `<HOME>` substitutes the private home path in this public copy. `FILE-MANIFEST.json` records both original private-byte hashes and sanitized public-byte hashes. Root private directory: `~/.codex/v4-project-lead/wp302-evidence/m5-observer-independent-20261204/`.
