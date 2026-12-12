# V4 project recovery entry

This checkout continues AI Coding Template V4. Do not initialize another project,
delete Git history, or follow the V3 template's new-project initialization recipe.
The product is a Multi-provider, Model-agnostic Engineering Resource Pool.

Read `docs/v4/V4_CHARTER.md`, `docs/v4/OWNER_DECISIONS.md`, and
`docs/v4/V4_WORK_PACKAGES.md` §0 and **all of §16, including later increments**.
Use `docs/v4/V4_ARCHITECTURE.md` and `docs/v4/V4_ACCEPTANCE_PLAN.md` for boundaries.
The work-package document is this project's task ledger; Issue #3 is its event
ledger. A template project's `.ai-org/state.json` is not this checkout's PMO state.
Do not create a replacement state store when recovering the Project Lead.

For a cross-machine handoff, start with `docs/v4/PROJECT_LEAD_HANDOFF.md`.
It is a dated navigation snapshot, not a new authority store or proof that the
old writer has stopped. Reconcile later ledger/Issue events before taking over.

For the original local installation, discover the existing broker from
`~/Library/LaunchAgents/com.ai-coding-template.v4.project-lead.plist`. Its working
directory contains `ongoing-work-checkpoint.json`, `session-binding.json`,
`continuation-config.json`, `notifications/`, `continuations/`, `operation-*.json`,
`publication-*.json`, and `runs/`. These are private machine records, not files to
commit. Missing configuration is a discovery problem, not permission to create
a second LaunchAgent or copy credentials.

Before taking Project Lead write responsibility:

1. Inspect Git status, remotes, all worktrees, stash, PR heads, current processes,
   checkpoints and unknown operations. Fetch every page of Issue #3 comments.
2. Verify the current native session identity, working directory and loaded state.
   Rebinding needs an authorized recovery instruction and confirmation that the
   previous writer is stopped/unloaded or fenced. Use the existing broker lock,
   preserve the previous binding and all journal/ACK bytes, and record the change.
   A different `CODEX_THREAD_ID` must not silently inherit Project Lead ownership.
3. Check authorization scope, activation count and expiry separately. A reboot,
   new session, new batch ID or GO never replenishes continuation budget. Ordinary
   OD-09 work does not require repeated approval; live provider execution still
   requires the independently reviewed exact launcher boundary.
4. Treat transport acceptance, actual model ACK, handling and delivery as separate
   observations. ACK only a notification actually received in model input. Label
   manual tests and natural scheduled runs separately. Do not replay closed
   feedback to manufacture a test or reuse an unknown operation with a new ID.
5. Save checkpoints in the established persistent directory. Temporary test paths
   cannot be the only copy of evidence. Record CLI version/configuration drift;
   historical authentication or sandbox evidence is not current live admission.

Issue #3 broker classification requires the role prefix at the start of a comment.
Put idempotency HTML markers after that prefix, never before it. During recovery,
compare the complete comments with the checkpoint and pending selector; zero
selected events does not prove every review was handled. Preserve old comments
and journals; record any missed review through the foreground handling path.

For a handled broker event, use the installed receipt vocabulary exactly:
`[Project Lead · 意见处理]` (or the applicable existing review-request prefix),
then one standalone `<!-- v4-pl:COMMENT_ID:SHA-or-unbound -->` line per event.
`评审处理`, `处理结果` and `v4-pl-handled` are not recognized receipts. Before
publishing, check the proposed body with the installed trusted `receipt_parts`;
after readback, reconcile `review_selection` against every Issue page. A prose
reference or private handled flag does not clear the public pending selector.

Candidate execution must retain A01 isolation: no host credentials, publishing
rights or unreviewed host execution. Use fixed reviewed launchers or isolated
fixtures. Do not import candidate modules into the credentialed broker.

Current M5 runtime finding (2026-12-04): the original outer profile failed an
owned synthetic KERN_PROCARGS2 environment-marker control. Pause candidate
execution through that profile; the old nine checks are insufficient to clear
this finding. The Owner-approved one-shot Docker B probe also failed and its
container was confirmed stopped/removed; that single authorization is used.
See `docs/v4/evidence/console-attention-20261204/README.md` and
`docs/v4/evidence/m5-preflight-20261204/README.md`. Preserve these failures and
require an exact independently admitted boundary before resuming candidate
execution. This does not disable the trusted fixed broker or erase prior records.

On 2026-12-06, Owner OD-12 authorized the sixteen bridge tests and necessary JS
environment preparation. A separate, exact Node22 offline/read-only container
package ran those sixteen cases successfully in author and independent runs;
see `docs/v4/evidence/bridge-runtime-20261206/README.md`. This is a limited pure-JS
test path, not admission of the failed M5 profile, Darwin runner, real browser or
other suites. Preserve the original failures and use the recorded exact inputs,
local endpoint and independent execution-boundary review when recovering it.

A separately reviewed browser/HTTP package at `97261f4311eb5be01e9539c315f96d95f20c2851`
subsequently passed five real Chromium cases in author and independent runs:
handshake, two actual server rejections, draft/register, and clean restart with
original Store/request bytes. See `docs/v4/evidence/browser-runtime-20261206/README.md`.
Its outer offline container is the boundary; Chromium's inner sandbox is disabled.
This admits only that exact finite test package, not grants, worker/provider
execution, the Darwin runner, other suites or a host-facing interactive service.
Validate changed public ready fragments with the installed trusted continuation
parser before publishing: projection `status=done` requires canonical
`state=accepted/closed`; keep specific Owner decisions separate from its supported
parent authorization reference. The four failed and restored natural poll rounds
are recorded in the same evidence directory.

Do not merge main, release, add fees, deploy another host, change permissions, or
take over unrelated projects without the corresponding authorization. Keep
historical scoped GO conclusions tied to their original SHA; component checks,
snapshot UI and this machine's notification recovery are not complete Alpha.

See `docs/v4/evidence/reboot-recovery/README.md` for the real 2026-11-29 reboot case.
The 2026-11-30 recovery and comment-format mismatch are recorded in
`docs/v4/evidence/reboot-recovery-20261130/README.md`.
The 2026-12-01 parser/audit and recovery-protection candidate is recorded in
work packages §16.19 and `docs/v4/evidence/broker-recovery-20261201/README.md`.
Do not assume that candidate has been promoted into the credentialed broker;
verify installed hashes and exact review/deployment records first.

For new-node readiness and work-session takeover, use `docs/v4/NODE_ONBOARDING.md`
and its two record templates. These are evidence/navigation, never a second PMO
state store. Initialization does not grant repository write ownership. Inspect
actual configuration scope and loaded tools; a config edit is not proof that an
existing session unloaded a service. This V4 checkout does not need database MCP
access: its project Codex config disables inherited `supabase`. Do not call that
service from this task/session even if an old tool catalog still exposes it.
Preserve work and reconcile identity before reloading; never copy credentials or
activate old session bindings to make a node appear ready.
