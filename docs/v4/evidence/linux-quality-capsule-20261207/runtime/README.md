# Linux capsule builder/mock runtime validation

The author executed the exact `79cbaf447985f9fcedc9c97dcc7168e234c943de`
capsule sources in the separately reviewed container domain. All **11 tests
passed: 8 owned-Git builder/contract methods and 3 checker mock methods**.
There were no failures, errors or skips. All 39 preflight checks passed, all 10
input hashes remained fixed, and both inner temporary/process cleanup and outer
container/seed/derived-image cleanup were observed complete.

Author execution: `2026-12-07T00:13:31.639424Z` through
`2026-12-07T00:13:34.665222Z`, actual controller exit 0. The actual command was
`/usr/bin/python3 -I -B <private-evidence>/linux-quality-capsule-20261207/runtime/run-tests.py author`.
The controller itself is trusted stdlib orchestration; candidate imports and tests
ran only inside the reviewed container after preflight. The exclusive author slot
was used once, without retry. Captured test stdout and stderr were empty.

## Exact package and boundary

- Controller SHA-256: `f9e8bb8ac0e5759673d912786d0781cd6307666177156a26f1f1de59bb0d4fa8`.
- Input manifest SHA-256: `02041e94784c8abb9558651447b29c1c68ee71bc44863047d367be4200a23ae8`.
- Six product/dependency Git files retain their exact source commit bytes;
  [SOURCE_BINDING.json](control/SOURCE_BINDING.json) lists Git blobs and hashes.
- Four control inputs supply the fixed suite, preflight, harness and sentinel.
  [suite-contract.json](inputs/suite-contract.json) identifies all 11 methods.
- Cached image: `sha256:c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4`.
- No image pull, installation, host mount/volume/port/socket, browser, service,
  provider, SSH or credential propagation. Root filesystem and packaged source
  were read-only; UID/GID 65534, capabilities dropped, no-new-privileges, network
  none, 1 CPU, 512 MiB memory/swap, 64 PIDs, 128 MiB tmpfs and 64 MiB shm.
- Inputs were copied into a never-started seed and a local derived image. The
  outside controller checked original identities/configuration before starting
  the test container and removed those exact owned objects afterward. The attach
  limit was 180 seconds; individual cleanup calls retained their existing bounds.

The [control diff](control/CONTROL_DIFF.txt) records the adaptation from the
previous reviewed guard harness. This preflight retains the original one-shot
literal network-denial observation. It is separate from the new checker's
unexecuted canary path and does not admit that checker's prospective protected
scratch/plan layout.

## Interpretation

The builder tests actually construct owned temporary Git capsules, verify original
binding/manifest/commit consistency, preserve the unchanged Darwin helper contract,
and exercise rejection/failure cases. The three mock methods exercise errno
classification and mocked platform/root/credential refusal. They **do call
checker `main()` on those mocked early-refusal paths**; no real checker filesystem
or network effect, successful main path, Linux collector, Gate, independent oracle,
acceptance signature or engineering approval is executed or produced.

The historical `SOURCE_BINDING.json` still records zero candidate executions at
package preparation. Actual later execution is recorded separately in the journal
and tool observation; the preparation snapshot is not rewritten. This runtime
result does not transfer an isolated fixture export to the original website volume,
nor upgrade that volume's revision-1 state into a delivery.

The parent SOURCE-only record remains historical. Runtime acceptance here is only
for these builder/mock cases. A real Linux checker domain and Linux
plan/collector/Gate integration remain separate work.

## Evidence

The author journal, all 40 original Docker output streams, exact control programs,
input manifests and preexecution review are preserved. Public copies redact local
private paths; [FILE-MANIFEST.json](FILE-MANIFEST.json) retains both raw and public
hashes. No source tree, credentials, image layers or temporary Git artifacts are
copied into this public package. The tests themselves validate and clean their
owned temporary Git artifacts.

The independent controller execution ran from
`2026-12-07T00:14:12.259321Z` to `2026-12-07T00:14:14.415271Z`, exit 0.
It separately passed the same 11 methods and 39 preflight checks, with all 10
inputs unchanged and inner/outer cleanup confirmed. Author and independent
repetitions are **11 tests verified twice**, not 22 distinct tests.

The [independent report](independent/REPORT.md), its actual tool observation,
journal and all 40 output streams are preserved separately. Its supplied public
files were copied byte for byte; its nested manifest retains original raw/public
hashes. Neither run permanently exports a generated test capsule: actual Git
construction is evidenced by the executed method assertions and bounded results,
and those owned temporary fixtures were cleaned as required.
