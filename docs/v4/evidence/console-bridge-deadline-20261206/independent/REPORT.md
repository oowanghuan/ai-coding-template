# Independent bridge response deadline review

**SOURCE GO** for `c9bd60ff6c4434661947240590db4d31d769af89`, limited to the
three files identified in `inputs.json`. Reviewer: `/root/independent_issue15`,
non-author. Runtime remains **BLOCKED / NOT RUN**.

The two JavaScript blobs are unchanged from initial review commit
`d4cbfcad9c1bbcc8942cf85ae191f4e6055929d8`. The independent review found the
existing Python wrapper still expected nine cases although the revised script
prepares sixteen. Final commit changes that one expectation to 16. This closes
BRIDGE-DEADLINE-R1 without altering old nine-case evidence or claiming a test pass.

## Source findings

The original defect is real at source level: unresolved fetch, body read or awaited
cancel prevents the existing client from reaching catch/finally, leaving busy set
and the unknown-operation handling unreachable. The server request-read timeout
does not bound this browser response lifecycle.

The change creates one fixed 120000 ms timer for the entire send operation. It is
not restarted per chunk. An explicit Promise.race can reject even if a fetch
implementation ignores AbortController. The abort signal is passed to fetch;
cancel is best effort with observed rejection, never an awaited prerequisite for
returning an error. The timer is cleared on success or failure.

An expiry guard runs after fetch and around each read, before parsing and after
parsing. A late fetch cannot acquire a reader, and a late read cannot continue the
stream. The losing promise cannot update task-flow; its eventual rejection is
observed by the race. No request replay or new operation/handle is introduced.

The unchanged client catches a rejected mutation, retains its original handle and
sets the existing sticky unknown state; finally releases busy. Register and
execute-fixture source cases check that subsequent read-only status reconciliation
can reveal a receipt without unlocking mutation. Read-only failures retain their
existing behavior. Capability handling, request action/payload shape, fixed origin,
no-cookie/no-redirect policy and response size bound remain unchanged.

## Prepared coverage and actual validation

Sixteen deterministic cases are prepared: the original nine plus seven covering
pending fetch / late success, late fetch rejection, pending body and cancel, body
failure with never-settling cancel, one timer across chunks with successful cleanup,
register timeout and execution timeout with persistent unknown state. The tests use
manual fake timers and a fake AbortController; they do not establish native abort,
stream cancellation, browser timing or real HTTP behavior.

This review used text/control-flow reading, exact Git/SHA256 comparison, a textual
case count and stdlib AST parsing of the Python wrapper only. JavaScript parser,
candidate import/execution, test execution, browser, HTTP request and actual timer
wait counts are all **0**. No unresolved source blocker was found in this scope.

A browser timer cannot preempt synchronous JavaScript or guarantee wall-clock
completion while the page is suspended. Timeout says the response was not obtained;
it does not prove that the backend stopped, rolled back or did not commit. Abort
and stream cancellation are best effort. Actual runtime admission, independently
executed tests and the real browser journey remain outstanding. This source GO
does not authorize those runs or change the broker, sandbox, budgets or approvals.
