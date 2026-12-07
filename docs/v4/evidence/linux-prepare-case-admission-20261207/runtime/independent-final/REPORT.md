# Independent actual-chain review

**CLEANUP VERIFIED; runtime remains BLOCKED.** The original prepare and isolated handoff completed. Record exited 2 before starting the checker. The original operation remains `unknown`, including `pending_effect=cleanup-original-absence`; successful compensation does not turn it into a successful record.

The exact source is Git `c5448078c19cfb6d09a6bccf04642a6ac3292d34`, with the separately pinned control, recorder and helper recorded in `inputs.json`. The run is `linux-document-retained-20261207`, case `document-acceptance`. Original registration was 07:08:18.507579 UTC through 07:23:18.507579 UTC, without renewal or replacement IDs.

| Actual stage | Observed result |
|---|---|
| Prepare | 14 returned Docker steps; never-started seed, copied Python bytes and original payload verified; derived image bound to original manifest. |
| Handoff | 23 helper Docker steps; original plan produced from actual capsule/oracle/domain; helper removal and exact absence records verified. |
| Record | Exit 2; six returned create/inspect/cleanup calls; created case never started. |
| Retirement | Seven returned calls, 14 original raw streams; original case absent, original seed removed/absent, original derived image removed/absent. |
| Checker / aggregate / Gate | Not run. No actual checker canary result or quality verdict exists. |

The actual Docker `Created` value was `2026-12-07T07:16:00.143087927Z`. The fixed host Python 3.9.6 rejects its nine-digit fractional timestamp in `datetime.fromisoformat(value.replace('Z', '+00:00'))`; an independent stdlib-only check reproduced `ValueError`. The original recorder calls this parser at line 549, after ownership validation and before writing `created.json` or invoking `start-case`. The same original inspect bytes successfully passed ownership checks during cleanup, and no `created.json` or start call exists. Together these facts strongly localize the failure to timestamp compatibility. The original stderr does not contain a line-number traceback, so this is evidence-supported localization rather than a claimed captured stack trace. Previous synthetic tests did not establish compatibility with this real timestamp representation.

The case remained in created state, PID 0, never started. The retirement seed inspect is byte-identical to the original post-commit seed inspect; its nonce/ID and never-started state match. The derived-image inspect is byte-identical to the original preparation image inspect. Exact remove outputs and rc=1, `[]` plus exact original-ID absence lines confirm removal. Every observed control CLI child exited. These observations cover the named owned resources, not universal process fencing.

All 108 original raw stream references across preparation, handoff, record and control calls were hash-checked against their journals. Independent work reconciled original records and source; it did not repeat any Docker operation or candidate execution. Original failures, review records and raw evidence remain unchanged. The final control journal hash is `62947c8f27d3b8781bc7ffc455f756aa75134105a4201d93ee2ce0e150f19eba`.

Evidence exporter `0a703621ec99d3ad457ba2edae7dddc84ec4cacd6bebe47cbc5d276605459220` received separate limited approval for one export of that final journal: fixed source reads, stable rereads, new output directory, explicit account-home projection, and hash/member proof for the private Python archive. It performs no candidate import, process invocation or daemon action. Export approval is not runtime acceptance.

No checker, collector aggregation, Gate, provider task, current Store authorization, Ubuntu website integration, full Lite or S15 acceptance is established. The original unknown record cannot be retried, renewed or silently replaced under this report.
