# Fixed expense checker: initial exact SOURCE review

Decision: REVISE. Reviewed the three pinned inputs in review.json by source/AST only: 20 prepared methods, zero imports or executions.

1. capture cleanup may raise from killpg, wait, selector/FD/stream close before returning captured stdout/stderr/status. Preserve those bytes, attempt the remaining owned cleanup independently, record errors and prevent a passing case.
2. The original ProcessExecutor binding hashes exactly six descriptor fields with canonical JSON and no newline. The current arbitrary synthetic binding fixture does not exercise that producer contract. Bind and test the actual descriptor bytes.
3. Checkpoint context epoch/token equality admits Python boolean/integer aliases; require original integer types as for source authority.

The pinned positive oracle uses string amounts, so the suggested bool/int output equivalence has no concrete trigger in these six cases. The bwrap status channel is separate from candidate stdout and missing/setup-failure status is rejected; upstream v0.11.0 source supports the intended protocol, but the installed binary behavior is not measured here. Reference: https://raw.githubusercontent.com/containers/bubblewrap/v0.11.0/bubblewrap.c (report_child_exit_status and JSON status emission).

No receipt is upgraded to an authenticated writer fence: source_stop_verified and engineering_accepted remain false. Runtime/library/namespace/cgroup admission and a complete native delivery pipeline remain outside this review.
