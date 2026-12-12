# Worker setup: duplicate dpkg identity revision

Advisor7465475546 identified that a later `Package: other` field could hide an earlier selected `Package: git` within the same malformed paragraph. Source `040f6abb7509837915cfc2c4029da0d375588b20` retains all selected identities before overwrite, marks every named target unknown on duplicate selected fields and prevents later valid paragraphs from erasing the conflict. The [narrow independent source review](source-independent/REPORT.md) remains separate from actual execution.

| Run | Unit methods | Actual CLI cases | Preflight | Cleanup |
|---|---:|---:|---:|---|
| Author | 21/21 | 3/3 | 39 passed | Complete |
| Independent | 21/21 | 3/3 | 39 passed | Complete |

Both runs had0test failures/errors/skips. The two added methods cover12 ambiguity combinations and one clean unrelated-package database; these variants are not counted as separate unit methods. [Independent report](independent/REPORT.md), [author result](author/RESULT.json) and original raw attach logs preserve actual observations. Harness durations were0.140 and0.136seconds, not whole-product benchmarks. The original [19-method validation](../worker-setup-validation-20261207/README.md) remains tied to47da35c and was not reset or relabelled.

Three pre-existing regex-string `SyntaxWarning` messages were captured in each run. They did not fail current assertions; [unit stderr](independent/unit.stderr.txt) preserves the full observed warning text and its hash is bound by the receipt. This result is not warning-free. General failure/output recording is capped; excerpts must not be described as unbounded complete logs.

## Exact package and limits

The [pre-execution review](runtime-review/PRE_EXECUTION_REVIEW.json) covers manifest `6a1f6de2b92cf0affff61aa46b2b205b3936ff5dce6221b13a18c732652412d6` and controller `8b41178d010174ca63a17506609d6fc68d8525a5a76fd464492168241dadb259`. [Git source references](candidate/source-git-refs.json) bind original product files; [manifest](candidate/input-manifest.json) and [controller text](candidate/run-tests.py.txt) preserve accurate inputs without duplicating the source tree.

The cached-image/nonce-owned never-started-seed/derived-image flow and read-only/nonroot/network-none/no-host-mount/no-host-port domain are unchanged. Candidate attachment remains bounded60seconds; fixed resources and all original cleanup rules remain. The runtime observes a Linux/aarch64 container, not the physicalUbuntu node. Exact-version and missing-version plans correctly remain blocked under those observations; no installation is performed.

This targeted repair and test result is not a complete Debian parser, one-stop installer, Worker registration, general Linux/provider admission or V4/Issue15 acceptance. It does not alter the separately frozen browser package. Public manifests bind original private hashes and fixed account-path redactions. Original source-independent evidence files remain untouched. `.log` files may require explicit inclusion despite Git ignore rules; no staging or commit was performed by this evidence assembler.
