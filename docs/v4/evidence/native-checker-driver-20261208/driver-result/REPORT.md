# Driver R2 actual independent result

Both separately identified runs passed 94 unique Python methods and 14 unique JavaScript checks. Counts are not doubled. All 89 frozen inputs, 47 preflight checks, 118 dependency files and both pinned Node executions matched. Each run’s 40 raw streams, 20 returned controller commands, original nonce/CIDs and cleanup were reconciled.

The original R1 failure remains intact: 93 Python passes, one fixture failure and 14 JavaScript passes. R2 changes only the fixture’s directory mode to 0700 and adds assertions showing the intended post-persistence expiry path was reached. Product guards are unchanged. The R1 independent slot remains unused.

Owned fixture processes ran in the reviewed cached offline container. Real native service, checker, cgroup, provider and website behavior was not exercised. Cleanup confirms stopped original identities and successful removal returns, not a later absence query.
