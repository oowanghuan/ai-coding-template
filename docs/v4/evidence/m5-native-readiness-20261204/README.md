# M5 WP-301 readiness audit — read-only, 2026-12-04 UTC

Executor: `/root/native_readiness`, independent metadata-audit subagent. This is not the implementation author or a native-worker admission signer. Parent retains all Project Lead responsibility.

Only installed binary `--version`/`--help` and the explicitly selected existing local Docker Unix socket were queried. No model request, CLI model session, login, credential copy, candidate module import, container mutation, image download, daemon change or public write occurred. Empty task-local Docker config prevented use of the user's Docker credential configuration. Raw command argv, times, exit codes, output hashes and binary paths/hashes are in metadata.json; output captures are adjacent.

## Actual observations

| Object | M5 observation | Comparison / implication |
|---|---|---|
| Codex | 0.173.0, native SHA256 `c1b28ffe0db1902e6b4e0c8c7df8c028cd0f4509e248ed13e0008bd3923df6f2`; standalone installation | Old Mac mini inspection was 0.172.0 with another hash and npm launcher. Native execution-boundary evidence cannot be transferred to this version. |
| Claude Code | 2.1.336, SHA256 `5ff7d132ea6b4c7bed79e6d51d617585a7e3dd24b69bec55904fbed685e47772` | Old record 2.1.334 differs. Actual help still excludes managed settings/plugins from safe-mode closure; bare does not use OAuth/keychain. |
| Docker binary | SHA256 `d47e67dc2187c8e9ea2bf9cb83f1fd4b7cfce95a34acaf9c31b6c38328b1efc9` | Exact match to the reviewed credential-free preflight proposal. No binary upgrade is needed for that proposal. |
| Local Docker server | Engine29.10.1, Desktop4.101.0, linux/arm64, kernel7.0.14-linuxkit | Explicit `<HOME>/.docker/run/docker.sock` responds; matches the old observed server version. No start/restart was performed or needed for this metadata read. |
| SecurityOptions | `["name=seccomp,profile=builtin","name=cgroupns"]` | The proposed pre-create builtin-seccomp precondition is presently observable. This does not prove namespace setup or candidate credential isolation. |
| Fixed Python image | `python@sha256:209c477b2d5268b578d813ae5a4668682b55252a5b32ad1148dd49e937119101` absent; exact `image inspect` exited1 with No such image | No pull attempted. Owner B authorization is still required before downloading and running the one preflight. |
| Preflight sources | Controller38335333…, probe96cd8c89…, test e77fca80… match exact proposal hashes | Current repository bytes match the independently reviewed fixture sources. Source comparison metadata records observed HEAD separately; author/main branch work may advance without changing these bytes. |
| Proposed private executable copy/journal | Controller/probe not at proposed promoted location; approved-preflight-1/execution.json absent | No existing preflight journal was found at the exact proposed path. This does not assert that arbitrary Docker workloads are absent; no other containers were inspected. |

## Compatibility findings from installed help

Codex `--ignore-user-config` explicitly still uses CODEX_HOME for auth; `--ignore-rules` excludes execpolicy files, and `--ephemeral` concerns persisted session files. None of these is an observed complete no-tools/credential isolation boundary. The 0.173.0 binary needs its own exact boundary review before a real model task.

Claude `--restricted` still permits managed settings and explicit --settings; `--safe-mode` still applies managed settings and managed-plugin hooks. `--tools ""` disables built-in tools, not every managed effect. `--bare` authentication uses API-key/apiKeyHelper instead of OAuth/keychain, so it cannot be substituted to bypass the project's existing-subscription boundary. Existing runspec.py includes --max-turns, which is absent from this version's help. Absence from help is NOT proof that the parser rejects it; this remains a compatibility fact to resolve without treating a print/model invocation as a metadata probe.

## Minimal next action before B

No daemon upgrade, trust/permission change or service restart is justified by this audit. The bounded preflight has the same Docker binary, source hashes and current security metadata. After explicit B approval, parent can revalidate those exact facts, reconcile the fixed operation name/journal, and promote only the reviewed fixed controller/probe into the approved private path before its single bounded run. Do not execute the repository copy on the credentialed host. Image digest/config inspection and resulting container boundary checks remain required in the fixed controller. CLI version drift does not require changing this Python-only environment probe, but it does block reusing old real-CLI admission evidence. Failure must remain BLOCK with evidence rather than relaxing seccomp/capabilities/network.

Passing B would only establish an environment precondition. Linux CLI binaries/versions, authentication separation, full tool/hook closure, native all-writer stop, real provider tasks and quota recovery remain separate gates.

## Product work that can proceed without B

1. WP-303 can connect the existing draft → registration → bounded document authorization → deterministic claim/prepared workspace flow to an explicitly synthetic fixed executor and existing evidence/Gate contracts. Test stale registration, revoked/expired authority and duplicate operation receipts in A01. Label the result synthetic integration; it does not admit a real provider.
2. WP-301 can make exact executable/version/argv compatibility and admission observations explicit in prepared resource selection, retaining unknown/unsupported until a reviewed observation exists. `bind_store_adapter` already requires a trusted boundary_check over a fixed manifest; do not replace that gate with an always-true callback or a self-reported flag.
3. WP-302 can complete the bounded observation/receipt prerequisites and failure handling in A01; one exited process/group must not become an assertion that arbitrary native descendants stopped.

No repository or live runtime configuration was changed by this audit. This report does not authorize B or a real CLI invocation.
