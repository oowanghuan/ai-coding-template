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
and `session_delivery.py`
`6b272a3663488ec38085406ceae88162f0642847f54309314c896665fea329b2`.
Account/repository constants are the existing public project binding; no private
configuration, tokens or actual session IDs are included.

The candidate changes these behaviors:

- Deliver the explicit Advisor advice roles (`协作建议`, `交付推进建议`, `交接协调`,
  `运维协调`, `主动巡检`, `整改`)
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
  requires foreground reconciliation and blocks continuation. It now notifies the
  existing session as a reconciliation item, without inventing a linked request,
  code approval, ACK or execution authority. Unknown initial Owner/Advisor roles
  remain visible blockers; only an exact later receipt can settle that audit.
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
  old binding retain their original bytes and lifetime counts. Legacy records
  continue counting against the original bounded budget. Unknown
  old-binding delivery still blocks. This does not perform or authorize rebinding.

## Issue #15: task-driven operation, not comment-driven development

Each poll reads the existing Work Packages fragment, including when activation
is disabled. `work_state` records the source SHA, current ready/blocked/done
projection and activation blockers; `unavailable` is never an empty successful
Ready Set. The foreground model maintains the original task ledger, performs
authorized work, arranges independent review, saves evidence/checkpoints and
updates the next action. The broker never imports or executes that work itself.

The JSON envelope marker stays `v4-continuation-ready:v1`; payload version 1 keeps
its exact historical 1..8/expiry limits. Version 2 is a finite goal plan with the
same ready/blocked/done projection, canonical lifecycle, responsibility, actual
authorization reference, next action, acceptance, update time and blocker. It
requires a separately operator-registered OD-10 `goal_authorization`, matching
grant ID/scope/WPs, and a pinned public decision receipt body. Changing a batch,
refreshing the read cache, or a technical GO cannot create that grant. Numeric
legacy limits and all old records remain unchanged; goal-mode records carry the
new authorization ID and cumulative lifetime activation ordinal. No new monetary
budget is invented. Two activations without changed substantive progress and
the persistent cooldown still stop unproductive loops.

Before any notification steer/add/start or continuation add/start (including
legacy bounded batches), the bridge uses one shared resource gate and reads only
`account/rateLimits/read` with `excludeResetCreditDetails=true` and
`supportsLunaReserve=false`. The current installed CLI schema declares
`ordinaryUsageAllowed` as backend-validated included-usage permission. Only
literal true admits a model activation. False, null, malformed/failed reads stop
activation and persist `resource-observation.json`. Percentages, elapsed reset
times, paid credits and reserve availability never imply recovery. A later true
response permits re-admission only through the same authorization, pause, task,
unknown-effect, thread and queue checks. No model quota probe, credit redemption,
fallback model, account switch or new fee is authorized. Existing in-flight
notifications still reconcile before any new activation.

A notification blocked before its first write persists as `pending_resource`,
with the original event, body/input fingerprints and client ID. It can be
re-admitted only if that input and the enabled session binding still match.
Quota loss after add leaves the original `queued` record and row intact; recovery
may start that exact row once. `start_intent` is never retried, regardless of
quota recovery. Notifications use their existing binding authority; task
continuations additionally require the current work authorization and ledger.
All three continuation write sites (new add, same-run start and recovered queued
start) re-read the enabled local binding after the final read-only checks and
before persisting the write intent. An idle old thread cannot override local
disable/rebinding. A known queued event remains intact on rejection; an unknown
start continues read-only reconciliation. The existing broker lock must also be
held by authorized local rebinding/stopping operations; the native API has no
transaction combining local configuration and a remote write.

The current app-server metadata read returned `ordinaryUsageAllowed=true` without
requesting reserve or reset credits. This proves the read interface is available,
not a real quota-exhaustion/recovery test. Candidate tests are synthetic and
native natural idle wake/delivery remain separate acceptance conditions.

Completion of all declared tasks stops development activation; blocked tasks
retain an owner/release reason. These are decisions from the original ledger,
not a second PMO state store. A model ACK never marks a task accepted. An exact
`[Project Lead · 换机接管回执]` header may carry idempotency markers; merely citing an
old event in such a receipt does not close it through the legacy prose fallback.

Tests in `tests/project_lead/` must run inside a credential-free A01 fixture with
this directory on `sys.path`. They use fake transport only. The exact isolated
harness and observed evidence are in
[the recovery evidence](../../docs/v4/evidence/broker-recovery-20261201/README.md).
Existing installed configuration remains outside Git. Natural delivery, actual
model ACK, handling and publication are separate live acceptance requirements.

The 2026-12-07 recovery found that two foreground replies had been published but
were still pending to the installed consumer: a review request lacked the exact
event marker, and `处理结果` was not a supported receipt role. For a new handling
reply, use `[Project Lead · 意见处理]` followed immediately by the original exact
`<!-- v4-pl:COMMENT_ID:SUBJECT_SHA_OR_unbound -->` marker lines. Before publishing,
check the proposed header against the **installed trusted** parser's pure receipt
functions; after publishing, read every Issue page and reconcile the original
events with the same pure selector before refreshing the Owner-read fingerprint.
Neither operation runs a poll or sends a notification. Do not infer handled from
ACK, a successful POST, or prose alone; do not broaden parsing to accept arbitrary
HTML as a repair. Preserve the original replies and observe the next natural run.
See [the actual recovery](../../docs/v4/evidence/worker-setup-preflight-20261207/recovery/REPORT.md).
