# Project Lead broker recovery candidate

This directory is a reviewable candidate for this project's existing OD-05
notification broker, not a new V4 task authority or a second scheduler. Do not run
it from a credentialed checkout or point the production LaunchAgent here. Review
the exact files, then promote fixed copies outside the repository under the
existing broker lock; preserve bindings, all journals/ACKs, limits and rollback
bytes. No deployment is performed by these files.

The starting versions are the already deployed `poll.py` SHA256
`1a864763d010c9452caab186d653e276ab1797e8d417f30140afac32b8a5e514`,
`continuation.py` `cbceee49b729f89730de517e69df3211e6bf559eb5dd5bf77ef6a7521caaebc8`,
and unchanged `session_delivery.py`
`6b272a3663488ec38085406ceae88162f0642847f54309314c896665fea329b2`.
Account/repository constants are the existing public project binding; no private
configuration, tokens or actual session IDs are included.

The candidate changes these behaviors:

- Deliver the two explicit Advisor advice roles (`协作建议`, `交付推进建议`)
  through the existing notification bridge even without a review request. Their
  object is `unbound`: incidental code hashes never turn advice into a code GO.
  Author and strict role parsing, exact body binding, real model ACK and later
  receipt deduplication still apply. Advice blocks continuation while unhandled;
  selection itself never grants execution rights or creates a prepared reply.
- Leave an already published operation journal byte-for-byte untouched when the
  same public receipt is still present. Unknown operations still reconcile using
  their original identity; no blind resend or replacement operation is added.
- Parse zero-column initial roles after complete ASCII blank lines and at most four known legacy
  markers. Unknown HTML, quoted/fenced roles and prose do not become commands.
  Author, earlier request ID and the request's reviewed SHA still have to match.
  Markers do not supply a missing review target; raw body hashes remain unchanged.
- Audit every authorized, strictly classified `[Advisor · 评审]`, including an
  unsolicited review with no matching request. Such reviews are visible in `review_audit.unhandled`,
  requires foreground reconciliation and blocks continuation; it is not silently
  queued, published, acknowledged or treated as execution authorization.
- Preserve exact historical receipts embedded in a new review request. A request
  merely mentioning old advice is not a receipt, for either request prefix.
  Both request roles require the exact event marker; the old ID/SHA fallback is
  limited to dedicated handling/decision receipt roles. One historical combined
  receipt (7211097725 accepting product input 7210691008) is frozen by both IDs,
  original SHA and both raw-body hashes. This narrow compatibility record cannot
  close edited inputs or future lookalikes. Duplicate input IDs fail closed.
- Recognize receipt markers only as independent column-zero lines in the header
  directly after the role, or the historical terminal marker block. Preserve up
  to four known leading legacy markers. Footer metadata accepts only the observed
  `v4-review`, `v4-control-entry-review`, `v4-preservation-lock-review` and
  `v4-resource-console-fixes` grammars; metadata alone is never a receipt.
  Quoted/indented text, inline examples, and backtick/tilde code fences cannot
  settle an event or unknown POST. Unfinished inline code or raw HTML conservatively
  prevents later footer recognition; use the canonical header for new receipts.
  The same parser checks prepared outbox markers, and dedicated legacy ID/SHA
  receipts exclude quoted/code lines. Raw history and input fingerprints remain
  untouched. This is a control format, not a general Markdown renderer.
  Role and receipt parsing share the same prefix scanner: it skips complete blank
  lines, including CRLF, but never strips spaces/tabs from a marker or role line.
  This applies before the first marker and between every pair of leading markers;
  indented examples and roles behind them cannot become protocol input.
- Retry transient GitHub GET failures at most three times, with 1/2-second waits;
  persistent failures remain failed reads. Never retry POST or an unknown native
  queue/start/steer operation. The unchanged calendar gives the next polling
  opportunity; this is not a daemon or an unlimited reconnect loop.
- Check local pause/expiry before opening native IPC. A missing socket cannot
  obscure an expired budget. Acknowledged records from an explicitly recovered
  old binding retain their original bytes and count against every budget. Unknown
  old-binding delivery still blocks. This does not perform or authorize rebinding.

Tests in `tests/project_lead/` must run inside a credential-free A01 fixture with
this directory on `sys.path`. They use fake transport only. The exact isolated
harness and observed evidence are in
[the recovery evidence](../../docs/v4/evidence/broker-recovery-20261201/README.md).
Existing installed configuration remains outside Git. Natural delivery, actual
model ACK, handling and publication are separate live acceptance requirements.
