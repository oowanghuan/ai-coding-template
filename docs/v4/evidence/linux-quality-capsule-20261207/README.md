# Linux fixed-document capsule — source and isolated validation

This finite WP-303 successor supplies a Linux-specific document checker and real
Git capsule builder. It does not run a collector, create a quality plan, sign an
acceptance, or change the existing Darwin collector/Gate/schema. The original source checkpoint used only AST parsing and hashes; its eleven tests were then NOT_RUN. Later exact isolated author and independent executions both passed **11/11 (8 Git builder/compatibility + 3 mock checker)**, with 39 preflight checks, ten unchanged inputs and cleanup confirmed. See [runtime results](runtime/README.md). The fixed checker has been called only through helpers and mocked early-refusal main paths, never its real canary effects or successful main path. [SOURCE.json](SOURCE.json) retains the earlier preparation inventory.

## Explicit interface

`framework/lite/linux_quality_capsule.py` provides
`make_linux_document_subject(trusted_run, git_root, extracted)` and
`validate_linux_document_subject(trusted_run, envelope)`. The builder consumes the
original `extract_document_delivery` capture (document bytes, original binding,
authority hash), checks their consistency, and constructs a fresh three-file Git
capsule. The returned shape is:

```json
{
  "format": "linux-document-capsule/1",
  "profile": "linux-fixed-document-checker/1",
  "capsule": {
    "subject": {"commit": "<actual Git commit>", "tree": "<actual Git tree>", "manifest_sha256": "<hash>"},
    "manifest": {"artifact.txt": {}, "check.py": {}, "delivery-binding.json": {}},
    "commit_object": "<actual commit object>",
    "entrypoint": "check.py"
  }
}
```

The nested capsule retains the original contract. The Linux wrapper is rejected
when directly passed to the existing Darwin `prepare_quality_plan`. Manually
unwrapping it is not a supported Linux plan integration or an admission bypass.
Original `make_quality_subject` and `QUALITY_CHECKER` bytes remain unchanged.
Existing pure Git/tree/manifest validation and canonical/no-link helper contracts
are reused; the self-contained Darwin launcher is not refactored.

The caller must separately reconcile and preserve the original export requests,
current Store authority, original review references, and independent oracle.
Self-consistent hashes do not authenticate those facts. Construction only uses
fresh disjoint caller-owned directories; partial failures are retained and cannot
be overwritten by retrying the same paths. There is no new task or approval store.

## Prospective checker contract, not measured isolation

The fixed checker accepts no caller-specified executable or target. It checks
Linux/nonroot, a limited known-credential-name absence condition, exact bounded
regular inputs, and these effect-specific denial observations:

| Fixed attempted effect | Accepted denial errno |
| --- | --- |
| Remove the owned scratch anchor | EPERM, EACCES, EROFS, EBUSY |
| Open the original protected `plan.json` for writing, without truncation | EPERM, EACCES, EROFS |
| Hardlink the fixed document into owned scratch | EPERM, EACCES, EROFS, EXDEV |
| One IPv4 connection to `192.0.2.1:9`, one-second timeout | ENETUNREACH, EHOSTUNREACH |

Success of a prohibited effect, an unexpected errno, a missing required file,
ECONNREFUSED, or a timeout fails. Error output contains booleans and errno numbers,
not credential values or file bytes. Document bytes are stdout data only after
the checks pass; an independent oracle must still evaluate them. These checks
cannot prove the absence of all credentials or independently admit an OS domain.
An ordinary writable temporary directory will not satisfy the protected scratch
anchor requirement. A separately reviewed Linux execution domain must supply and
protect the original plan placeholder, trusted inputs, scratch anchor and evidence.
The current Docker synthetic website domain does not automatically provide that
collector boundary.

## Validation scope and remaining work

Eight builder/contract methods cover actual Git construction, original Darwin
compatibility, wrapper/profile rejection, binding/Git/input mismatch, links,
unknown files and preserved partial construction. They created actual owned temporary Git capsules during the later exact isolated runs, validated them through the executed method assertions, and cleaned them; permanent test capsules were not exported. Three checker
unit methods cover effect-specific errno, dangerous success/unexpected errors,
and platform/root/credential preconditions using mocks. Passing those mock tests
would not be a real Linux canary result. The opt-in test variable is a selector,
not authorization or isolation.

The builder/mock runtime step is complete. Real canary execution still needs a separately reviewed protected layout; the tests do not admit it. A later Linux
plan/collector/Gate integration must preserve independent expected-output and
original delivery bindings; this change does not implement that integration.
There is no live provider call, new signature, acceptance, or quality receipt.

Previously successful isolated website exports belong to those test fixtures.
The persistent original website volume's recorded revision-1 state is not that
export and supplies no document delivery for this capsule. No evidence is moved
between those identities.

## Exact non-author source review

Source commit `79cbaf447985f9fcedc9c97dcc7168e234c943de` received [independent SOURCE GO](independent/REPORT.md). That historical SOURCE conclusion did not execute the eleven methods. The later [exact runtime review](runtime/independent/REPORT.md) now covers their isolated builder/mock results. It does not cover real Linux canaries; their protected case/plan/evidence domain and the later collector/Gate integration remain separate work.

The [scheduled continuation evidence](pulse/README.md) distinguishes queued transport, actual model ACK, executed work and completion. This finite result does not close S15 or turn the original website volume into a delivered document.
