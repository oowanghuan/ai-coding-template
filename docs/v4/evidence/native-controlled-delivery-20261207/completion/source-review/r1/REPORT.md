REVISE CMP-R1: result-adoption persistence failure must remain unresolved in read-only status.

The owner assigns new inputs before preserving provenance. The completion collect path records a persistence-failed flag, but status does not honor it, allowing non-durable observed rows to project recovery or submission and clear the pending state. The correction must retain the original Store facts while blocking actions and preserving durable unknown history. Prepared tests need a failure after the committed result, not only before the first effect.

No candidate imports or execution. The author separately identified a constructor implicit-executor-binding guard and is revising it. The external strong recovery observer remains a trusted dependency requiring separate actual admission.
