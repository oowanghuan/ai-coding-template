# Original packaging failure, retained

The original controller `4096b2e7…` failed its strict derived-image configuration comparison. Docker Desktop added `desktop.docker.io/ports.scheme=v2`; the pinned base configuration, seven base layers plus one, original operation and nonce otherwise matched. This original attempt started **no test container and executed 0 candidate tests**.

Its journal remains failed with image cleanup unresolved at that time. The never-started seed was already removed. A separate, independently reviewed cleanup re-read the exact retained image ID/config/layers, removed only that image and observed `No such image`. `cleanup-reconciliation.json` supplements the original failure; it does not rewrite it as a successful test.

R2 changes only the exact fixed Desktop label expectation, the distinct author-r2 role and explanatory text. No arbitrary label allowance, input change or runtime permission relaxation was introduced. Original/private versus public hashes are bound by the enclosing manifest. The sanitized journal only replaces local private paths; its historical failed result is retained.
