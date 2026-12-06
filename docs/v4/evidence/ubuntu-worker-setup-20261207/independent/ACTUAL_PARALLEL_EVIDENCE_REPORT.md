# Independent read-only parallel baseline reconciliation

Reviewer: `/root/independent_issue15`. No candidate code, remote command, model call or test was executed by this review.

**The original two-task batch remains FAILED.** A’s original verifier raised FileNotFoundError for the expected workspace-root expense_summary.py before creating its verification intent or running cases. B’s original verifier was not started. Both generated programs were instead placed in task-created subdirectories. The checkpoint and original result are identical and retain this failure.

The original 15 source inputs match reviewed manifest `2ab3e0f193e612d0b868b8064da19995c07de4abed11a13ab263c07ea515c5b0`. Both no-model preflights passed 10/10 with before/after positive controls. Each node launched one actual CLI, passed its first real tool environment check and exited 0. Raw command output records four passing model self-tests per node; these are distinct from the external oracle.

192 samples observed both real CLI processes alive, spanning 50.61937 seconds. Coding including cleanup took 55.12185 seconds. Aggregate sampled RSS peaked at 623874048 bytes, including wrappers; minimum sampled MemAvailable was 6216105984 bytes. Every tracked cleanup reports no remaining observed process or cleanup error. This is observed process cleanup, not proof that a sealed execution domain has no writers. CLI overlap is not proof of simultaneous provider computation.

The separately named posthoc location diagnostics each completed 6/6 original oracle cases. Both explicitly retain `original_artifact_location_contract_passed=false` and `posthoc_location_diagnostic=true`. I independently reconstructed each generated program’s bytes from the original shell heredoc text without executing it: hashes match the respective diagnostic intent and result (A `10091aa1a69d87f4355ee81caeb168dd0738785baf1b4b90b7fec1f3e40cc134`; B `63fcc1205936f4f2e8ee43758413f7de4d90027ef5410fd73931a157343442c9`). The local runtime archive contains no standalone exported program files, so this specific comparison uses original command bytes plus remote diagnostic receipts.

These observations support the limited functional diagnostic result and identify an artifact-location contract gap. They do not turn the original batch green, authorize four-way load, establish Worker integration, or close V4 / Issue #15 acceptance. Exact input hashes and observations are preserved in `actual-parallel-evidence-review.json`.
