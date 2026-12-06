# Hosting R2 independent source review

**SOURCE GO only** for the exact seven input hashes in `source-inputs.json`. Controller `ad6fd8d455cfbb3c72880515be678085766ea2b172ee1ae5c59fcd16bf30b513`; service entry `ae316fa39ecfdefd9084258349f99dab31df7585d19589c981545f401b83ede7`. Initial REVISE evidence remains separate.

All three findings are closed in source: runpy entry now matches actual argv0; original seed identity and never-started state are rechecked around commit; each startup requires its own fresh preflight observation and sequence. Five new contract cases are prepared alongside nine fake proxy cases. All 14 are NOT_RUN. Review used text/hash and stdlib AST only; no candidate import, socket, container, volume or service was created.

The fixed host relay does not accept arbitrary target/command or rewrite authority. Pending mutation intent precedes forwarding, ambiguous return/delivery preserves unknown, and exact original container stop is separately observed. Restart retains the same CID, volume, finite startup decision and original Store/provenance; it does not repair unknowns or renew approval.

The input pin is still deliberately zero in this reviewed version. Binding a future manifest changes the exact controller and needs review. Actual proxy behavior, volume ownership/copy semantics, restart and uncertain-write recovery require an isolated validation package before activation. Existing no-volume browser acceptance does not cover this new hosting domain. Cooperative file locks are not universal writer fencing. No provider or engineering acceptance is implied.
