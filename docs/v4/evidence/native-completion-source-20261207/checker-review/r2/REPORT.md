# Fixed expense checker R2 — independent SOURCE review

**SOURCE GO, limited to the fixed six-case smoke producer and prepared unit contracts.** The three exact hashes are in review.json. All 23 methods are NOT_RUN; this review used text, JSON, hashes and AST only. R1 and its REVISE conclusion are preserved separately.

All three R1 findings are closed in source:

- Cleanup errors are individually retained. A failed signal/wait/close no longer skips the other cleanup attempts or discards captured stdout/stderr/status. The real capture loop has prepared fake-transport cases for interrupted collection and post-EOF close failure. Any cleanup error keeps the case unverifiable; EOF/reap facts are not invented.
- binding.json must contain the original ProcessExecutor six-field canonical descriptor, without a trailing newline. The fixture now constructs the actual executor (without starting it), compares its fingerprint, and includes repinned malformed/newline/wrong-workspace rejection cases.
- Original checkpoint context epoch/token require integer types; boolean counterexamples are prepared.

The fixed original oracle remains unchanged. Its positive amounts are strings, so the earlier numeric/bool equality concern has no trigger for these pinned expectations. Dedicated bwrap status bytes remain separate from candidate output and setup/timeout/missing-status outcomes do not pass negative cases.

No runtime, process-stop or Store-acceptance GO is issued. The input observation still explicitly says writer stop is unverified; output preserves source_stop_verified=false, engineering_accepted=false and checker_domain_admission=not_asserted. Six smoke observations are not full engineering acceptance. Exact installed bwrap status behavior, libraries, mount/namespace containment and resource/descendant-stop boundary need a separate frozen runtime review. The native cgroup/caller changes are outside this three-file verdict.
