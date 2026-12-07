# Tool-entry R2 isolated mock validation — prepared, NOT_RUN

Exactly 51 methods in seven explicit classes from the frozen R2 source package.
No test discovery or imported fixture classes. The original R1/R2 and old validation
slots are unchanged. The unchanged six product files provide only the original
fixed policy argv and its package import closure; this is not a product worker run.

The inherited controller uses the exact cached arm64 image, never-started seed,
readonly copied inputs, nonroot UID/GID 65534, network none, no host mounts/ports,
1 CPU / 512 MiB / 64 PIDs, /tmp 128 MiB noexec and shm 64 MiB. The original 47
preflight checks and 118 cached dependency files remain required, even though these
stdlib helper tests do not use the third-party dependencies. No pull or installation.
The attach budget remains 180 seconds and original finite cleanup/unknown behavior.

Only owned temporary file helpers are real within tests. All process, fork, exec,
signal, rlimit, thread and socket calls require explicit test mocks, with harness
backstops and zero backstop calls required. The preflight itself retains its reviewed
bounded network-denial checks before candidate imports. No real Codex/SSH/systemd,
cgroup, bwrap, provider, mock HTTP listener or checker is started by the suite.
The source sender is not an executable test input; no Ubuntu path is mounted.

Future commands, only after exact nonauthor package/domain approval:
`/usr/bin/python3 -I -B <this-package>/run-tests.py author`
and the same fixed command with `independent`, each once. No roles have run.

Full raw unittest failures are bounded and retained, with explicit truncation flags;
inputs are hashed before/after, imported framework origins are checked, and owned
/tmp cleanup and no-child observations are separate from outer container cleanup.
A successful mock suite would not admit the real Ubuntu tool-entry canary, prove
production catalog/CodeMode equality, or upgrade the strong native stop observer.
