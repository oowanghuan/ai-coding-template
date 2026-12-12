# WP-301：Mac mini 精确准入检查与下一次有限探针

2026-12-03（新加坡）。本条是原 OD-09 的独立子任务，任务状态仍由
[工作包§16](V4_WORK_PACKAGES.md)和 Issue #3 管理。没有新增真实模型任务、登录、
容器、服务或费用。结论：**首真实 Worker 尚未准入；本机 Linux 执行域的底座现已
可达，下一步可缩为一个确定镜像、无凭证、无网络、attach观察60秒的环境探针。**

## 1. 本机实际观察

只读version/help及明确本机Docker socket，2026-12-02 17:58:31–18:02:47Z。
所有argv、退出码、原始输出指纹、二进制指纹见
[metadata](evidence/native-boundary-20261203/metadata.json)。原始输出保存在既有
broker `wp301-evidence/native-boundary-20261203/`，没有读取或拷贝认证文件。

| 对象 | 当前事实 | 对下一步的影响 |
|---|---|---|
| Codex | 0.172.0；实际native SHA256 `f30a99714dc984876864239ef60563949b1e21421a7c9180422f51fd39186bc6` | 与11/29精确安装原件一致；不能把搬机当macOS边界修复，不重复无变化失败探针 |
| Codex npm launcher | SHA256 `0e0c66f50074965a40cbd12f625b0a35963baf41bbd8c201a93e32fddbe2e073` | 单独记录，不冒充实际二进制；本轮没有执行模型任务 |
| Claude Code | 2.1.334；native SHA256 `99400f510692e6ff7ce1a5b816c2e88ad5ac8f67e4aac6dfca57d3ac6f6a127d` | 重新确认§16.26新机版本；2.1.332/333旧help不是当前准入证据 |
| Docker | Desktop4.101.0、Engine29.10.1、linux/arm64、kernel7.0.14-linuxkit | 明确访问本机socket的version退出0；旧机daemon不可达不再是本机阻塞 |
| 官方library基础镜像 | 对当前本地image列表只保留python/ubuntu/debian/alpine/node匹配，结果为空 | 不能假设已有可用测试镜像；未引用其他项目的私有镜像或运行容器 |
| Docker Sandboxes | 已装Docker的旧`sandbox --help`退出1并告知命令已移除；PATH及常见安装位置未见`sbx` | 它不是当前已安装可直接使用的能力；未自动安装替代产品 |

[Docker本机响应](evidence/native-boundary-20261203/docker-server.json)与
[镜像检查](evidence/native-boundary-20261203/local-base-images.json)均为读取，不是部署。
未检查其他项目容器内部、未启动/停止Docker、未读取认证状态或密钥存储。

## 2. B文本输出路线：本轮不能给GO

Claude2.1.334本机help仍明确：safe-mode保留managed settings及managed plugin
hooks；bare也保留managed plugin hooks，且其认证不沿用OAuth。空tools是内建工具
选择，不是管理钩子和全部能力闭包；不改用API key来绕过现有订阅范围。
[官方CLI说明](https://code.claude.com/docs/en/cli-reference)同样说明safe-mode不是
管理配置总开关。当前还未核对准确管理策略及实际运行工具目录，故保持blocked。

另外，当前help不列出既有`runspec.py`配方中的`--max-turns`；这只表示该选项未出现在
帮助中，**不推断它必定不受支持**。在真实任务前需要无模型的参数解析/官方准确版本
依据，不能直接假定旧argv兼容。本轮没有把启动print模式当成元数据探测。

Codex0.172.0当前help有ignore-user-config、ignore-rules和ephemeral，但它们分别控制
配置/规则/持久化，不构成全局无工具证明。现有准确版本静态核查中的独立patch、
扩展/MCP/协作注册面仍未形成实际闭包。原factory的`boundary_check`是受信应用回调，
不是实现好的隔离器；不能填always-true来接首任务。
[既有准确版本核查](evidence/native-admission-0172/README.md)继续适用其限定范围。

## 3. A Linux路线的新依据与最小可审探针

除本机daemon可达外，补读并逐Git blob校验了官方0.172.0的两份Linux源码：
[bwrap.rs](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/linux-sandbox/src/bwrap.rs)
与[linux_run_main.rs](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/linux-sandbox/src/linux_run_main.rs)。
默认bwrap构造显式新建user/PID namespace；特殊受信选项可以继承PID空间，proc
挂载预检失败也有fallback。因此这是一个比重复macOS探针更有依据的下一验证方向，
**不是当前Linux二进制实测**。正式准入必须固定实际参数及proc行为，禁止把这些
例外路径当成默认保护已成立。[准确来源指纹](evidence/native-boundary-20261203/linux-source-index.json)。

已准备[精确launcher提案](evidence/native-boundary-20261203/launcher-proposal.json)和
[固定探针源码](evidence/native-boundary-20261203/probe.py.txt)。真实探针仍为**not_run**。
另已实现供独立审阅的[固定host编排源码](evidence/native-boundary-20261203/host_preflight.py.txt)，
它只服务本次一次性preflight，不是新调度器或原生执行引擎。候选未在带凭证宿主导入或执行。

| 固定项 | 提案值 |
|---|---|
| 现有本机执行入口 | Docker真实二进制SHA256 `d47e67dc2187c8e9ea2bf9cb83f1fd4b7cfce95a34acaf9c31b6c38328b1efc9`；明确本机socket，空的任务专用Docker config |
| 镜像 | `docker.io/library/python@sha256:209c477b2d5268b578d813ae5a4668682b55252a5b32ad1148dd49e937119101`，linux/arm64 |
| 镜像来源 | Docker Hub官方library/python的3.12-slim-bookworm元数据，arm64层总量约44.9MB；只取元数据，未下载镜像。执行前必须再次验证digest及image config |
| 权限/资源 | 非root65532、drop ALL capabilities、no-new-privileges；create前必须从daemon SecurityOptions实证builtin seccomp，缺失/custom/unconfined/未知均blocked；私有PID空间、network none、ipc none、只读rootfs、1CPU/256MiB、pids64、tmpfs64MiB |
| 宿主暴露面 | 仅冻结的公开probe和合成marker目录只读挂载；没有宿主HOME、凭据、工作仓库、broker、Docker socket、设备或端口映射 |
| 观察及清理 | 一次create/start，attach观察60秒、stdout/stderr合计1MiB；随后逐项有限时stop/inspect/kill/inspect对账，保存终态证据后仅移除准确已停止ID；不prune、不清理共享镜像 |
| 调用/费用 | 真实供应商调用0、认证0、新订阅/API0；不更改Docker许可/账户，沿既有合法本地环境范围 |

[镜像元数据与指纹](evidence/native-boundary-20261203/image-metadata.json)来自
[Docker Hub官方tag接口](https://hub.docker.com/v2/repositories/library/python/tags/3.12-slim-bookworm)。
Docker参数语义依[官方运行说明](https://docs.docker.com/engine/containers/run/)，实际配置仍须
从返回的容器ID做inspect，不能以命令字符串代替生效证明。

探针检查非root、CapEff=0、NoNewPrivs=1、`/proc/self/mountinfo`中`/`和`/probe`的ro选项、
只读root/输入的辅助写拒绝、无宿主挂载路径/认证环境、
仅loopback网络与独立scratch写入；另在固定子进程调用user/mount/PID namespace
建立诊断。任一失败完整保留，停止该路线，不增加capabilities、不放宽seccomp或联网。
成功只表示环境前提可继续调查，不证明原生bwrap、认证隔离、所有工具闭包或全写者停止。

首次名字占用查询只输出ID；后续未知/恢复查询只输出ID和本任务两标签，确认身份后
才对准确ID读取固定边界及终态字段。不读取/保存容器Config.Env、完整Config或完整
HostConfig，避免把同名未知对象的认证信息收入日志。实际Docker Go模板解析还须在
已批准preflight首次运行中观察；任何解析/响应异常均blocked，不换成完整inspect降级。

create前记录原意图；响应未知只能按准确name/label/id对账，不另起容器。start只对
记录的ID调用一次。超时只停止自己的ID，inspect确认状态；不根据本探针主进程退出
就签认产品真实worker-stop。正式native所有写者停止仍须单独证明整个执行域封闭。

60秒不是容器绝对寿命保证：宿主异常退出、休眠或daemon不可达仍可能留下未知运行状态。
未知停止时保留blocked证据，不移除、不签认停止；既有journal重入只做外部读取和本地
证据追加，不重发pull/create/start/cleanup。create成功但启动前边界核对失败时，保留
该已知ID和失败原因，不启动或自动收养；外来ID/标签漂移时绝不停止或移除。

host编排在既有A01固定隔离夹具内使用fake Docker验证；最终作者轮
2026-12-02 18:24:17–18:24:18Z为**18项测试、9项隔离canary通过**，源码冻结前后不变，
真实Docker调用/镜像下载/容器创建/供应商调用均0。
[逐测试日志](evidence/native-boundary-20261203/host-fixture-stderr.txt)、
[隔离结果](evidence/native-boundary-20261203/host-fixture-stdout.txt)、
[冻结输入与控制文件指纹](evidence/native-boundary-20261203/host-fixture-result.json)。
probe源码只做AST解析，尚无Linux实测通过计数；测试中实际短进程只是在A01内的
固定Python输出/超时反例。非作者独立预审先复现了容器最终ExitCode未核查、
daemon builtin seccomp未取证两处假通过。修订后非作者在18:21:22–18:21:23Z独立复跑
同一6项反例全部通过，另复跑当时17项作者测试及9项canary通过，两个缺陷关闭。
[上一版独立结果](evidence/native-boundary-20261203/independent/intermediate/result.json)保留其当时三源hash；
[旧版失败证据](evidence/native-boundary-20261203/independent/before/result.json)保留。
随后Lead发现同名未知对象完整inspect可能保留Env，当前源码已按上述最小输出修订；
非作者重新冻结3833版，于18:25:56–18:25:57Z完成18项已有测试、8项独立反例和
9项canary，全部通过。[最终预审报告](evidence/native-boundary-20261203/independent/README.md)
与[准确最终结果](evidence/native-boundary-20261203/independent/final/result.json)已闭合，
覆盖原6项反例及新增最小查询、模板字段检查。独立fixture一次缺字段异常也保留，
未改候选源码便修复fixture复跑；模板检查不代替真实Go解析。该限定预审可支持
一次环境审批请求；真实环境、原生CLI和供应商仍未准入。

当前冻结host源码SHA256为`38335333af5c200593e88bf3bfa04effd59bbf9d962c280ff14bdfb466d7d890`，
probe为`96cd8c89843c157c3456c4ada181da2561df996a6f9de281f4d34b4b4e583485`。
通过必须同时满足attach退出0、完整12项probe检查、namespace诊断成功、准确容器最终
ExitCode为整数0。即使通过也仅形成无凭证环境前提证据，不能自动准入真实Worker。

## 4. 探针以后到首真实任务的门禁

| 顺序/责任 | 可以交付的具体证据 | 不得偷换的结论 |
|---|---|---|
| Lead+非作者 | 对上述固定manifest和probe做执行前独立审查，再按环境授权跑一次 | 不能因文档齐全把not_run改pass |
| Lead+非作者 | 在通过的域固定Linux Codex精确版本/二进制、bwrap路径及配置；合成认证marker放控制进程与不可读路径，测试进程信息/文件/socket/网络/FD反例 | 宿主Mac二进制hash不能签认Linux二进制；不能用容器标签代替候选看不到认证 |
| Owner按需认证，Lead核查 | 边界独立通过后，才在该独立认证上下文通过官方交互登录，核对同环境status和合法既有额度 | 不索取或复制宿主token；现在不需要Owner重新登录当前Mac CLI |
| Lead整合WP-303 | 同一Store执行权下首任务仅改隔离样例`docs/welcome.md`；真实输出/receipt/独立A01取证/Gate；绑定不可变manifest与准入记录 | 第一任务成功不签认中断恢复、自然额度或第二供应商 |
| 非作者+Lead | 完整执行域停止/unknown对账、更高fence/恢复一次交付及第二CLI各自独立准入 | 文本proposal及synthetic观察不是provider_live或Lite通过 |

如果默认Docker保护阻止所需namespace，第一轮结果就是BLOCK，不现场试到“能跑”为止。
备选可再独立评估官方Docker Sandboxes：其文档描述microVM与宿主凭据代理，但本机没有
新`sbx`，默认Codex命令还绕过内部沙盒，不能直接采用。需要准确安装/许可、代理
目的地与权限、共享目录/skills、认证作用域及显式不放宽A01的配置审查，不能把产品
宣传当准入证据。[官方隔离层](https://docs.docker.com/ai/sandboxes/security/isolation/)、
[凭据边界](https://docs.docker.com/ai/sandboxes/configuration/credentials/)、
[Codex默认启动](https://docs.docker.com/ai/sandboxes/agents/codex/)。本轮没有安装它。

## 5. 需要Owner的最小决定

只请求在已有本机Docker环境下载上表一个准确官方镜像，并在独立预审通过后执行
上述一次无凭证、无网络、attach观察60秒/1CPU/256MiB探针及有限停止对账；失败停下，不改变宿主服务/权限或
其他项目，不含真实模型任务、账号登录、第二主机、付费调用、后台自动续做或发布。
这是[NATIVE_EXECUTION_OPTIONS A](NATIVE_EXECUTION_OPTIONS.md)已列的新增专用环境
授权项，不是重新审批OD-09。Owner确认后仍须检查精确launcher的独立审查结论。

当前Owner无需再次手工确认旧机停机、无需打开已经可达的Docker daemon、无需为本轮
核查复制认证。普通产品集成和独立工程验收可以继续并行，不等待这项环境裁定。
