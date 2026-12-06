# Hosting guards: isolated unit validation

Author and independent runs each passed the **same 14 fixed cases**: nine fake socket/forwarder checks and five runpy/mocked seed/entry checks. Each run passed **38 actual preflight checks**, preserved all nine fixed input hashes, and confirmed inner fixture/process cleanup plus exact outer test-container, never-started seed and derived-image cleanup. Repeated execution is not 28 distinct tests.

| Run | UTC interval on 2026-12-06 | Cases | Preflight | Inner / outer cleanup |
|---|---|---:|---:|---|
| Author | 22:24:58.505026–22:25:01.450984 | 14/14 | 38/38 | true / true |
| Independent | 22:25:39.165318–22:25:41.390130 | 14/14 | 38/38 | true / true |

Exact executed controller SHA256: `5f2931c85468ef7c6058baf1672cf359a5d18d7b0bb114cb94e59bb0cf731317`. Input-manifest SHA256: `c3a45ac3dbb03c0c33806b6376bede3cd48f746319aa8069931cf80167e96bb4`. The harness source label `hosting-R2-bound-SOURCE` is a scope label, not a Git commit; exact tested source bytes are pinned individually by the input manifest. Read [independent runtime review](reviews/runtime/REPORT.md) and [pre-execution review](reviews/preexecution/REPORT.md).

The fixed cached Linux arm64 image ran Python 3.12.3 with UID 65534, readonly root, network-none, no host mounts, volumes or published ports, 1 CPU, 512 MiB memory/swap limit, 64 PIDs, 128 MiB tmpfs and 64 MiB shared memory. Preflight included the one literal unreachable-network canary. Candidate imports occurred only inside this separately reviewed container. The test cases did not invoke Docker, create listening sockets, import the application framework or execute workers.

Both runs captured one `SyntaxWarning` for the non-raw `\-` regex escape at `/input/hosting.py:120`. It did not fail the tests and remains in each original stdout/result plus `unit.stderr.txt`; this is not warning-free evidence. The initial controller's wrong BASE and mismatched result-format integration defects were corrected before any run. That original unexecuted source is preserved at `controllers/run-tests.r1-base-not-executed.py.txt`; it is not a failed runtime. The dated STAGING record's `executed:false` reflects preparation time, while the later journals establish the actual executions.

This result covers fake-I/O forwarding and mocked lifecycle guards only. It does **not** establish actual localhost serving/relay, named-volume ownership or persistence, clean service restart, host unknown-response recovery, live provider execution or engineering acceptance. Those service behaviors remain a separate exact package and test task.

Both sets of 40 original Docker stdout/stderr streams, including empty logs, are retained under `author/logs/` and `independent/logs/`. Private tar archives remain private with their size/hash references. FILE-MANIFEST.json binds each retained source record's raw SHA256 to its public bytes and states any redaction/projection. Machine-specific private paths are replaced; fixed container paths and synthetic fixtures are retained. Controller/input `.py.txt` files are review artifacts, not installed launchers. Nested review manifests describe their original review exports; this directory's manifest binds the final public bytes.
