# Linux document receipt chain — source and isolated contract validation

This WP-303 slice connects the accepted Linux document capsule to a fixed,
record-only quality collector and the existing read-only Gate. The original
SOURCE checkpoint performed no candidate imports or execution. Subsequently,
the exact isolated author and independent runs each passed **29/29 contract
methods**, with 47 preflight conditions, 118 dependency-file hashes and 16
unchanged inputs. See [actual runtime evidence](runtime/README.md). The test
case transcripts remain synthetic inputs, not observations of a real quality
recorder or its protected execution domain.

## What the code connects

`framework/lite/linux_quality_handoff.py` prepares an explicit
`linux-document-quality-plan/1` from the original capsule and delivery binding,
an independently specified acceptance oracle, and externally supplied review,
controller, recorder and execution-domain pins. The independent oracle retains
its own expected bytes; actual stdout cannot become its specification.

`framework/quality/linux_receipt_collector.py` reads original records from the
one fixed `trusted_root/records` directory. It does not launch cases, accept
commands or call execution callbacks. An exclusive aggregation intent preserves
an interrupted or refused attempt. The API cannot overwrite that intent and
offers no automatic retry or replacement-ID path. The trusted caller must retain
the original identity and reconcile any unknown outcome; constructing another
directory is not a recovery procedure.

The explicit Linux branch of `framework/quality/gate.py` starts only after the
external trust-file pin and registered plan hash are verified. It rereads the
original records and logs, recomputes the result and compares the entire
aggregate. A stored `passed` field is insufficient. Existing Darwin plan/schema
definitions and the default Darwin collector entry remain separate.

## Trust and identity boundaries

The chain binds the original submission/CAS, delivery artifact, Git capsule,
fixed checker, oracle, policy/domain, collector, controller and recorder. Each
logical case maps to its fixed inner paths, original operation, container
identity and external record directory. Missing or conflicting records,
duplicates, unknown outcomes, truncated logs, absent stopping/cleanup evidence
and skipped/nonrequired cases cannot produce a verified pass.

Hashes establish correspondence with independently selected inputs; they do
not authenticate their origin or establish OS isolation. The real external
recorder must protect its original intent, terminal and log files from the
candidate. A caller-generated trust hash or a receipt's own assertion of trust
does not satisfy that requirement. The synthetic fixture deliberately supplies
test-only pins and fabricated recorder observations to exercise the contract.
Preserving the original binding fields checks correspondence, not current Store
authorization, expiry or a fresh right to execute. Those remain the trusted
caller's existing authorization and original-operation reconciliation duties.

## What remains before real Linux quality execution

The exact source inputs and 29 tests have now been validated in a separately
reviewed, cached isolated domain, including an independent rerun. This exercises
record parsing and Gate behavior; it does not establish a real recorder.

Actual execution requires a separately reviewed external recorder/controller,
protected T and receipt paths, per-case tmpfs layout, original intent persistence,
exact case lifecycle/cleanup and real checker canaries. The earlier whole-container
builder/mock tests supply none of that admission. Original website volumes,
expired grants, Store acceptance and signing remain outside this slice.

Exact source commit `ac8ec7b0e99f862ca88eb6d326d072cc22796fe5` received
[independent SOURCE GO](independent/REPORT.md). The [six-file source manifest](SOURCE.json)
and [29-method inventory](TEST-SOURCE.json) retain the original AST/JSON and
Git/hash preparation checkpoint, then **29 prepared methods, zero executions**.
Later execution is recorded in the separate [runtime report](runtime/README.md).
All eight original schema
definitions and the original Darwin collector/handoff bytes remain unchanged.
SOURCE GO is not runtime, frontend, Alpha or S15 acceptance.

Advisor comments 7468047115 and 7468048513 arrived during this already active
source task and were actually ACKed. They give limited GO to the preceding
capsule source and its eleven builder/mock validations respectively, not this
new receipt-chain implementation. They add no authorization or runtime admission.
