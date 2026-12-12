# Lite document delivery and quality CLI

Run these candidate commands only inside the reviewed execution boundary, with
the project Store available and the controller's quality inputs protected. This
entry currently supports completed, released synthetic document deliveries.
It does not admit a real provider or start the collector.

```sh
python3 scripts/v4_lite.py export-delivery --root /project --input /inputs/delivery.json
python3 scripts/v4_lite.py prepare-quality --root /project --input /inputs/quality-request.json
```

`delivery.json` contains the **original** `registration`, `authorization` and
`submission` objects, each with `operation_id` and its exact original `payload`.
Keep those request files and IDs; do not reconstruct an authorization or create
a replacement submission. `export-delivery` prints `lite-delivery-export/1`,
including the captured bytes and existing `worker-delivery-binding/1`.

The trusted controller independently reviews and freezes that capture using the
existing document capsule contract: `subject/artifact.txt`, `subject/check.py`
and `subject/delivery-binding.json`, with a real Git commit/tree/manifest. Its
separate acceptance oracle must specify the expected result independently of
the submitted bytes. It also supplies the separately reviewed fixed collector
at `trusted_root/collector.py`. A hash calculated from candidate output alone
does not establish review, authorization, freshness or OS protection.

`quality-request.json` has exactly this structure (placeholders are illustrative,
not usable review pins or approval):

```json
{
  "format": "lite-quality-request/1",
  "delivery": {
    "registration": {"operation_id": "original-registration", "payload": {}},
    "authorization": {"operation_id": "original-authorization", "payload": {}},
    "submission": {"operation_id": "original-submission", "payload": {}}
  },
  "quality": {
    "trusted_root": "/protected/quality-run",
    "scratch_root": "/writable/quality-run",
    "run_id": "document-quality",
    "capsule": {
      "subject": {}, "manifest": {}, "commit_object": "original real Git commit", "entrypoint": "check.py"
    },
    "oracle": {
      "format": "document-acceptance-oracle/1",
      "wp_id": "original-document-wp",
      "wp_revision": 4,
      "criteria_ref": "independent acceptance specification reference",
      "tests": [{
        "id": "document-acceptance", "required": true, "input": "", "expected_exit": 0,
        "expected_stdout_sha256": "independently specified expected output hash",
        "timeout_seconds": 5, "skip_reason": null
      }]
    },
    "reviewed": {
      "binding_sha256": "controller pin of raw delivery-binding.json",
      "capsule_sha256": "controller pin of canonical capsule object",
      "oracle_sha256": "controller pin of canonical separate oracle",
      "collector_sha256": "independently reviewed fixed collector pin"
    },
    "python_version": "controller-observed system Python version"
  }
}
```

The capsule object is the existing `make_quality_subject` result. Canonical JSON
uses sorted keys, compact separators, UTF-8, and no nonfinite numbers. Each pin
is a lowercase SHA-256 string; all required checks must be unskipped. The roots
must be canonical, disjoint directories, with the subject beneath the trusted
root. Preserve the entire input request unchanged alongside the controller's
review references; the CLI revalidates all three original operation receipts.

On success, stdout is the **unextended `quality-plan/1` object** for the existing
collector; it does not carry an independent reviewer's identity or approval.
The trusted controller must freeze and retain the original request and its
review references. The plan's manifest binds the delivery binding, which carries the
source authority hash and submission operation ID. Registration and authorization
requests remain in the preserved input file, not in a second state store.
Invalid or stale input exits 2 with a JSON error on stderr and no plan on stdout.
The CLI rejects a capsule different from the current delivery, changed review
pins/oracle, changed source authority, expired grants and stale receipts. It
does not silently refresh hashes or approvals; reconcile and review a new
capture when appropriate.

The controller must keep inputs frozen, register the plan through the existing
trusted quality mechanism and run the reviewed collector and independent Gate.
Neither CLI success nor artifact-level Gate success changes Store acceptance,
signs a review, or constitutes complete V4/native delivery. Repeated observations
detect observed races in the cooperative Store; they do not create an OS seal.
