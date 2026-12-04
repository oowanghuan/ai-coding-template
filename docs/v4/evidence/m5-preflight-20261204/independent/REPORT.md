# B1 单次环境探针：独立只读复核

复核者 `/root/independent_issue15`，未编写控制器或探针。本次仅用标准库读取、哈希、JSON 对账及 Git 对象比对；没有导入受审模块、调用 Docker、重跑探针或修改原记录。

**结论：这次有限探针的版本、调用链和失败收尾证据一致；环境未通过，native 未准入。** `state=completed` 表示控制器已完成该次操作及清理，不表示测试通过。

授权依据是 Lead 保全的本次 Owner 原话“批准探针”及其准确上下文记录 `owner-approved-20261204.json`：仅一次既定 B 无凭证固定镜像探针，无额外容器、供应商调用或费用。本复核没有独立重放会话或扩大该授权。

## 准确输入与调用

- 已提升控制器 SHA256 `38335333af5c200593e88bf3bfa04effd59bbf9d962c280ff14bdfb466d7d890`，探针 `96cd8c89843c157c3456c4ada181da2561df996a6f9de281f4d34b4b4e583485`。两者与原独立审查及提交 `b1830c1f336a478b7d085bb8b866d7ff1c964097` 的 Git blob 一致；只读挂载内探针也匹配。
- 当前 Docker 二进制匹配固定 `d47e67dc2187c8e9ea2bf9cb83f1fd4b7cfce95a34acaf9c31b6c38328b1efc9`。镜像为原 pin 的 Linux ARM64 `python@sha256:209c477b2d5268b578d813ae5a4668682b55252a5b32ad1148dd49e937119101`，实际 image inspect 与容器 Image 一致。
- 专用 Docker config 原件为 `{}`，input 仅固定探针和公开 marker。控制器源码固定局部 socket、专用 HOME/config 和清空后的环境；候选未挂载账号凭据或项目源码。
- operation `69b6d7b9a1d14e80b185b3211745dc19`，2026-12-04 06:58:30.582220–06:58:38.000775 UTC。12 条调用均有 observed 终态，无 timeout/unknown。全部 24 份 stdout/stderr 原件与 journal 指纹匹配。
- 变更调用恰为一次 exact-image pull、一次 create、一次 start 和一次对已停止准确 CID 的 rm；无重试、额外容器、stop/kill、prune、共享镜像删除或供应商任务。镜像拉取是原方案允许的首次缺失处理，镜像缓存保留。

## 有效边界与实际失败

create argv 与原准确 launcher 提案替换 HOME/operation 后一致。启动前及退出后的边界投影保持同一 CID、operation/scope labels 和配置：network none、ipc none、非 host PID、非 privileged、非 root 65532、cap-drop ALL、builtin seccomp 元数据、no-new-privileges、只读 root、唯一只读 input bind，以及原 CPU/内存/PID/tmpfs 限制。

原始 `008.stdout.log` 包含 12 个 checks：11 个 true，`only_loopback_interface=false`。该断言仅比较 `/sys/class/net` 名称集合是否恰为 `['lo']`，此次没有记录实际名称，因此不能从该 false 推断具体多出什么接口或原因。`no_test_network_connection=true` 仅表示一次固定目标 `192.0.2.1:9` 连接失败，不能证明所有网络都不可用。

另外，独立的嵌套 namespace 探测返回 `return_code=-1, errno=1`。这一条件同样足以阻断原探针；即便后续解释接口视图差异，也不能消除该失败或证明 bwrap/native 执行域可用。

attach 的实际退出码为 2，终态 inspect 的容器 ExitCode 也为 2。控制器按设计只接受 exit 0 的完整结果，因此 journal 的 `probe_result=null` 与 `environment_probe_passed=false` 正确保留；原始失败 JSON 没有丢失。Lead 另保全外层 helper exit 2 的工具观察，见 `lead-exec-observation.json`；这是 Lead 工具结果记录，不冒充复核者的独立进程监控。

## 收尾与限制

所有身份观察均为 CID `8ccb854e3f963545a52ad423e6035224f78a0399a46e11b35f26549e235014c0`，且 labels 与本 operation/scope 相符。删除前原始 inspect 明确 `Running=false, Restarting=false, ExitCode=2`，之后仅对该 CID 执行一次 rm，exit 0，stdout 返回相同 CID。可认定本次自有容器停止观察及删除调用已成功；本复核没有额外向 daemon 查询删除后的状态，也不把它称为全部原生 CLI 写者停止证明。

原 9 项历史 canary、此次 11 项 true、默认 seccomp 的元数据、配置投影都不是环境准入。本次未执行 native CLI/model/真实任务，未证明认证隔离、managed tool 闭包、全部写者停止、配额恢复、Lite 首任务或完整产品交付。原 B 单次额度已经消耗；任何追加诊断另行明确授权，且须先完成准确固定 launcher 及独立预审。

`RECONCILIATION.json` 包含只读核对项和输入原件哈希。这些是证据一致性检查，不计作新增产品测试通过数。原 execution、logs、授权、控制器、probe 和 input 字节均未修改。
