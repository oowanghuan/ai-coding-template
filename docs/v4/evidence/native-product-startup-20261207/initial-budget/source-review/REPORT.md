# Initial budget registration — independent SOURCE review

**GO_SOURCE_ONLY** for the two exact files below. No must-fix finding in this scope. This is not runtime or installation admission. No candidate module was imported or executed; tests were not run.

## Exact input

- `framework/local/store.py`: `a61f344cab39bb7db61064314a51fd6a879ce4cbcafb7741049497eb404cb986`
- `tests/local/test_initial_budget.py`: `9b38b4b7892d07f02f5c5ed3dc13bcb73bb2da96d672ce6d2e0d9bfeeef2f894`

## Findings

- `Store.change` rejects non-integer revisions before the new action, reuses the existing authority lock and atomic commit. New operations require exact current revision. Same-operation/same-intent replay returns the original receipt without another write; changed payload or actor conflicts with the original intent.
- The new action uses the existing Owner-principal check, exact four-field string payload, original Store/project identity, and a nonempty bounded decision reference. It only changes an unpaused Lite/local_git project's `unknown` budget to `available`.
- Existing authorization, assignment, checkpoint, workspace, fencing-token or delivery records block this entry. Non-planned work or retained authority/submission references also block it; any earlier initial-budget receipt prevents a new initial operation even if later data says `unknown` again.
- Skipping `_expire` for this action prevents the initial-budget attempt from fencing or rewriting historical assignments as a side effect. Rejections occur on the detached state and do not commit. Existing transaction validation remains in place.
- Replaying an already committed original receipt does not restore a later exhausted budget or clear a pause. This historical observation does not grant new execution rights.
- The receipt explicitly records no execution authorization, no worker start, zero task grants and no fees caused by this operation. Native task authorization continues through its separate exact registration/risk/scope/expiry checks.

## Prepared verification and limits

The new test file contains **12 explicit methods, all NOT_RUN**. It prepares installed Store/Git checks, precise state-change comparison, separate native authorization, strict input/CAS rejection, before/after commit failures, original replay, later exhaustion/pause, duplicate initial registration and retained execution-history rejection. Such tests require a separately reviewed isolated runtime harness; they are not all pure mocks.

Review used the actual shared `change`, `_owner`, `_commit_change`, schema/shape, authorization and fixture contracts. No numerical budget, provider entitlement or payment balance is observed. Owner identity and decision provenance remain the responsibility of the already trusted controller; no browser route or credential mechanism is added. History checks apply to retained original Store records, not to a reconstruction that discards history. This review does not assert all future callers are authenticated or that the complete native delivery journey is ready.
