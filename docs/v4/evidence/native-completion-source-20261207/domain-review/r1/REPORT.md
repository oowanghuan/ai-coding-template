# Native cgroup integration R1 SOURCE review

Decision: REVISE. Six exact source/test hashes are in review.json; 51 prepared methods, zero imports/executions.

CGROUP-R1: ProcessExecutor._supervise can discard previously captured stdout/stderr when the new native-domain stop raises. Its exception path stores unknown status but bypasses the only raw-stream writer. Preserve the original bounded buffers independently, including write errors; retain unknown and the single cleanup budget. A prepared case must collect actual fake stream bytes before the stop failure.

CGROUP-DOC1: Remove stale statements that no Console caller exists. The new trusted launcher/bind/wrapper source exists, but is not installed or admitted.

Reviewed paths include explicit stop, authority revocation, timeout/output limit, EOF/wait failure, supervision initialization/error, normal exit verification and restored original invocation. Domain handling uses original registration and inode, never shared-parent stop; external removal without child wait remains unknown. None defaults retain prior behavior.

The release gate only prevents execution on EOF/failure before a complete valid release; after valid release parent death can race execution. No all-writer fence, credential isolation, runtime canary, Store recovery acceptance or end-to-end native delivery conclusion follows from this review.
