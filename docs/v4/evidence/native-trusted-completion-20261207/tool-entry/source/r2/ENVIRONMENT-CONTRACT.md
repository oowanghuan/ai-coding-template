# Exact 0.174.0 exec-tool environment — R2 SOURCE

The old six-variable sandbox-direct assertion was not the actual exec-tool
contract. This correction changes no launch features, inherited credentials or
permission policy. It checks the original process environment rather than
normalizing/removing unknown keys in the probe.

Original upstream commit: `2d42293d1d32079068f1e4ed8aa70fdbf146ec01`.
The following original source bytes are pinned under official-extra and checked
against the complete original Git tree retained by the investigation:

* `core/src/unified_exec/process_manager.rs:92–103,128–132,1550–1564`: ten exact
  UnifiedExec environment defaults, thread ID, original call ID, session/version,
  apply-patch setting, active named permission profile.
* `core/src/exec_env.rs:40–81` and `protocol/src/shell_environment.rs:6–8,37–49`:
  exact keys, override order and constant values. Profile metadata itself is not
  proof of enforcement.
* `protocol/src/{thread_id,session_id}.rs`: UUID display representation. Only
  canonical lowercase UUID-shaped values are retained, never arbitrary text.
* Existing investigation `core/src/tools/code_mode/delegate.rs:324`: nested call
  IDs use `exec-<UUID>`. Direct uses the fixture's original fixed call ID. The
  trusted controller checks the result's call-ID form against the actual request
  tool selection; it never changes model metadata to choose a route.
* `core/src/tools/runtimes/mod.rs:129–142` and
  `install-context/src/lib.rs:17,277–286`: optional package codex-path prepend.
  PATH accepts only `/usr/bin:/bin` or the exact pinned release's codex-path
  followed by those two directories; no discovered/arbitrary PATH is accepted.
* `core/src/tools/handlers/unified_exec.rs:151–175`: omitted login follows the
  false original allow_login_shell policy. This is a non-login shell execution.

The probe requires the configured HOME/TMPDIR/PWD and sandbox network marker,
all ten UnifiedExec defaults, exact 0.174.0 version, fixed v4native profile and
apply-patch=1. It separately requires the three original identity keys and fixed
PATH choices. The only optional shell bookkeeping is `SHLVL=1` and
`_=/usr/bin/python3.14`; these are the bounded non-login shell values, not claimed
Codex-added runtime metadata. Anything else fails. The raw environment is never
exported: a failed check produces no context; a successful check exports only
thread/session/call IDs and the fixed selected PATH. No auth values are read or
retained for diagnostics. Three prepared cases cover exact allowed values,
missing/changed/extra keys, and rejection of the old six-key assertion.

This is still SOURCE-only. It does not prove the actual installed shell's observed
environment, production catalog equality, isolation or admission; actual mismatch
must preserve the original failed slot, not widen this contract on the fly.
