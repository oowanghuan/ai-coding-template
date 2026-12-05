# Independent console bridge source review

**SOURCE GO; functional acceptance and runtime admission remain BLOCKED.**

Reviewed commit: `b7493558cde020ac1ba5ff6f486f4c0d2e660faf`. Baseline: `05370993004ddbcbcce8d67b99c2d9a05eb2dcfd`.
Reviewer: `/root/independent_issue15`, non-author model reviewer. The reviewer did not write implementation or test source, run a candidate, or publish this report.

All 10 changed files were read and bound to Git blobs/SHA-256 in `source-inputs.json`; working-tree bytes matched those immutable inputs at final review. Seven Python files were parsed with stdlib AST only. JavaScript was read as text: no JavaScript parser or runtime was invoked. Referenced contracts and the read-only stdlib HTTP parser references are separately listed, not claimed as newly tested dependencies.

## Findings and corrections

- **R1, source corrected:** HTTP limits now apply before the inherited parser buffers headers. A custom reader uses an absolute monotonic read deadline, a 2 KiB request line, cumulative 16 KiB / 64-header limit with only one overflow sentinel, and a 128 KiB body bound. Duplicate/folded/malformed headers, unsupported framing, Content-Encoding, Expect and Upgrade are refused. The 5-second limit is for request reading, not controller execution.
- **R2, source corrected:** failed static GET or rejected-request output no longer automatically implies a possible task write. Private `mutation_possible` metadata marks actual entry into draft/register/authorize; the wrapper preserves uncertainty for lost mutation replies. The flag is not an HTTP field. Unexpected POST dispatcher exceptions are handled conservatively.
- **CSP, source corrected:** the fixed serving path transforms only its copied index policy and adds the bridge script. The repository's static index retains `connect-src 'none'`; serving metadata alone is not assumed to override it.

These are static findings and static corrections, not reproduced failing/passing executions. `early-review.json` preserves the unfrozen review checkpoint; it is not the final review identity.

## Scope assessed

Trusted bootstrap parameters fix project, actor, scope and the external private artifact directory. Browser routes cannot provide approval provenance or select host paths. Append-only request versions, durable attempted records and Store receipts preserve original IDs/payloads; missing receipts after attempts, partial publication and unknown history block recovery. Lifecycle inode/PID checks and flock address cooperative controllers sharing that same directory. Fork handling avoids explicit unlock of the parent's shared open description.

Transport validates fixed Host/Origin/Bearer, framing, strict JSON and five actions; public result projection is checked before and after detached serialization. Capability is carried in a fragment, removed before asynchronous connection, then sent only as a Bearer header to the fixed loopback origin. The client uses no cookies, redirects, automatic retries or token storage. Streamed response size is bounded; the existing client retains its original handle and sticky read-only state after mutation uncertainty.

Additional independent source reasoning covered a large final header after earlier budget consumption; static/rejected-response disconnects; retained future versions after tip rollback; child-held lock references; and a committed receipt observed after a lost register reply. These paths were **not executed**.

## Prepared cases, all NOT_RUN

| Source group | Prepared count | Executed |
|---|---:|---:|
| Bootstrap methods | 15 | 0 |
| Transport methods | 16 | 0 |
| Server methods | 10 | 0 |
| Client bridge checks | 9 | 0 |
| New Python wrapper for those JS checks | 1 | 0 |

The server source includes an intended actual synthetic Store → HTTP → registration → close → restore journey; it has not run. No old checks were rerun or credited again. Candidate imports, candidate Python execution, JS execution/parsing, browser sessions, service/container starts, provider calls and new model sessions are all zero during this review.

## Remaining boundaries

No unresolved source blocker was identified within this finite slice. This does **not** admit the current M5 A01 or failed one-shot B environment, authorize a new probe, or activate a service. An exact independently admitted launcher and functional verification remain outstanding.

The lifecycle lock does not fence arbitrary Store writers, other directories/hosts, native workers or hostile same-UID processes. Hashes do not authenticate approval or detect replacement of an entire internally consistent history. The trusted caller must preserve provenance and enforce the intended writer boundary. Asset capture assumes protected reviewed resources and is not source admission. ASCII QuickJS fixtures are not browser Unicode/layout/network evidence.

This conclusion does not establish complete frontend delivery, Lite/Alpha acceptance, native execution, independent Gate acceptance or Issue #15 completion.
