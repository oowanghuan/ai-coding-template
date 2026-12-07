# Completion validation package: REVISE before execution

Exact source e5b61a335f346a70d0c7d9fd9b57212f60aaabc6. No candidate imported or executed. Both original roles remain unused.

## PACKAGE-R1

Pinned preflight REQUIRED differs from its pinned input manifest. manifest_fixed_required_files will reject before loading candidate.

## PACKAGE-R2

Selected NativeConsoleCompositionTests requires V4_NATIVE_CONSOLE_COMPOSITION=1; harness sets only the two older selectors. All 15 composition methods would skip and the run would fail. Set the fixed selector only after exact outer preflight, before importing selected tests.

The current source is also being revised separately by its author; this report does not grant execution for the superseded package. Freeze updated source, suite counts, preflight set, manifest and all linked controller pins before final review. Existing boundary design is unchanged; actual runtime preflight/cache/cleanup remains to be observed.
