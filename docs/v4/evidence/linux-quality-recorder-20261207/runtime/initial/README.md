# Original validation outcome — retained failure

Exact source `0003bbb43519a8c466fe8e01c68bbf436e7aa3ed` ran once in the
independently reviewed author slot, 02:15:34–41 UTC. All 47 preflight checks and
118 dependency-file checks passed. The 65 methods completed with **64 passed,
one error, zero failures/skips**; this package did not pass.

The error was in the negative-test setup: writing directly to the owned immutable
`T/subject/check.py` raised `PermissionError` before the intended recorder
rejection assertion. Its original traceback is preserved in
`author-run/12.stdout.log`; it is not reclassified as a successful negative test.
All 19 frozen inputs were unchanged, inner cleanup passed, and the outer
controller observed stopped original containers and removed them and its derived
image. All 20 original CLI steps returned; no unknown step remained.

The original independent slot was not used. The test-only revision replaces the
owned temporary file before creating the invalid checker, retaining the same
re-pinned manifest and refusal assertions. It changes neither product logic nor
host permissions. A separately reviewed corrected input package retains this
failure and its original identities; it does not overwrite or retry this slot.

`private-public-copy-map.json` binds private raw bytes to public copies. Only
account-home spelling is redacted. The input tar is retained privately; exact
Git source and control hashes are available without publishing a binary archive.
