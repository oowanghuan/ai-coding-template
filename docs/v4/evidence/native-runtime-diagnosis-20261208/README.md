# Native website entry and actual runtime diagnosis

This continues the original WP-303 first-delivery task. The website entry is a
fixed prospective trusted caller over the existing product; these observations
do not mean that the live native website or full delivery has passed.

## Executed checks

- Website entry: eight unique helper methods passed in author and independent
  isolated runs. They exercise original projection and external gate handling,
  with owned files and a fake gate. Product main, Ubuntu dependency ABI, HTTP,
  provider and checker execution were not exercised by these eight tests.
- Code Mode diagnostic helpers: 74 unique mock methods passed in author and
  independent isolated runs. Both original runs retained 47 preflight checks,
  118 cached dependencies, exact inputs, 20 returned steps and 40 raw streams.
  Counts are not doubled by the independent rerun or added across overlapping
  historical suites. Cleanup is the original stopped inspection and remove
  response; no extra post-delete absence query is asserted.

## Actual Ubuntu observations

The fixed diagnostic CLI run preserved the original 32-PID/512-MiB test limits,
1-MiB file limit and separate 64-KiB output bounds. It added only fixed host
stderr logging. The retained Code Mode host error is `failed to spawn thread`,
with OS error 11, `Resource temporarily unavailable`. Both captured streams
are complete: 668 bytes stdout and 1030 bytes stderr, no discarded bytes.
No tool probe result was produced. This establishes a concrete thread-creation
failure, not which resource limit caused it. Original failed operations remain
immutable; no live provider request occurred.

The protected-checker positive scene ran once. Its outer launcher completed,
reaped its process and observed its original namespace init absent. The first
inner bwrap attempt exited 1 with 210 bytes of namespace-permission stderr and
an empty status stream. The checker report is incomplete: one unverifiable
case, zero passes out of six planned cases. The manager remains unknown and did
not reach its final unchanged-input check. The two later negative scenes were
not activated. Outer exit 0 is not a checker or stop-admission pass.

A separate fixed read-only observation found AppArmor enabled, restricted
unprivileged user namespaces enabled, and the installed bwrap policy that
stacks a child profile with `audit deny capability`. The loaded-profile list
was permission denied. This is consistent with the observed nested-namespace
failure, but does not prove the original active profile or exact denial cause.
No host policy or permission was changed.

## Continuing the same delivery

The next implementation keeps host policy intact and gives each fixed case one
isolated namespace, with trusted checking and evidence outside candidate code.
Original case identity, release barrier, PID/stop evidence and unknown outcomes
must remain explicit. CLI diagnostics will be compared with the existing
product's resource configuration instead of assuming a smaller test limit is
equivalent. Exact revised source and runtime boundaries still require review.

Concrete setup and original installation actions are being prepared through the
existing installation/Store APIs. No real Store ID, provider quota, current
authentication, task grant or engineering acceptance is fabricated. Full native
website, first delivery, Lite/S15 and issue 15 remain unaccepted.

`PUBLIC-PROJECTION.json` maps preserved private originals to public bytes. Only
the private account-home prefix and node IP are replaced with literal labels;
embedded hashes still identify original evidence. Public controllers are not
runnable frozen packages.
