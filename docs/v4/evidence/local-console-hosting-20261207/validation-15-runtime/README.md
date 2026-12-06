# Hosting guards: new 15-case revision

Author and independent runs each passed the same **15 fixed cases**: ten fake socket/forwarder checks and five runpy/mocked seed/entry checks. The additional test covers SO_REUSEADDR only, fixed loopback binding and active-listener conflict rejection. These are 15 distinct tests, not 30. Original 14-case inputs/runs remain unchanged in `../validation-runtime/`.

| Run | UTC interval on 2026-12-06 | Tests | Preflight | Inner / outer cleanup |
|---|---|---:|---:|---|
| Author R2 | 22:39:06.815659–22:39:08.884420 | 15/15 | 38/38 | true / true |
| Independent R2 | 22:39:45.543656–22:39:47.926231 | 15/15 | 38/38 | true / true |

Exact controller SHA256: `25ad222e31ce1b92c523c79e85e70d4e438c16708728aeadcea27fd1277b0158`. Input manifest: `0a0833d810060112d6cf8e9f77977700a905d58a000c8aa092e60e8aaef9fa6d`. Both runs preserved all fixed input hashes and confirmed test-container, never-started seed and derived-image cleanup. Each result records zero failures, errors, skips, expected failures and unexpected successes, with exact case names. Read [independent runtime review](reviews/runtime/REPORT.md) and [exact boundary review](reviews/preexecution/REPORT.md).

This separate cached Linux arm64 test domain uses Python 3.12.3, UID 65534, readonly root, network-none, no host mounts/volumes/published ports, 1 CPU, 512 MiB memory/swap, 64 PIDs, 128 MiB tmpfs and 64 MiB shared memory. Preflight includes the fixed literal unreachable-network canary. Tests use fake I/O and mocked seed observations; they do not invoke Docker, listen on sockets, execute the fixture or import the application framework. Actual hosting observations are separate.

Both runs retain the one `SyntaxWarning` at `/input/hosting.py:120` for the non-raw regex escape. It is not a warning-free run. Full 40 stdout/stderr streams per role, including empty streams, are retained with path redaction and original hashes; private tar archives are hash-referenced. Exact test/controller inputs remain available as non-installed review copies. STAGING's `executed:false` records preparation time, not the later runtime outcome.
