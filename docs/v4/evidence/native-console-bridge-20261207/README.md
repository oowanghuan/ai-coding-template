# 原生编程任务的控制台接线

继续原 `wp303-native-first-delivery`。本目录记录同一 Store 中固定编程任务的登记、原有限批准、执行请求和页面观察；不把旧合成文档流程换名为真实 Worker 交付。

## 当前实现

- 固定 `ubuntu-expense-summary/1` 编程任务：仅根目录 `expense_summary.py`、`README.md`、`tests/test_expense_summary.py`。任务正文与根产物路径一致，修正历史基线中“新样例目录”与验收路径冲突的问题。原基线失败记录不改写。
- 沿用原 Store 的登记、有限授权、claim、prepare、CAS 和操作回执。可信启动参数选择任务类型；浏览器不能选择 actor、宿主路径、SSH 地址、命令、模型或评审摘要。
- 原生执行通过现有 `ProcessExecutor` / `StoreBinding` 组合，默认没有启动器。保留原启动 intent、状态及未知结果，不因页面刷新或重新连接派发第二次。
- 页面区分原生任务与合成示例，显示原操作编号。资源视图绑定同一项目和同一来源；快照导入不会切换操作项目。失去写响应、任务状态倒退、产物摘要替换均不能重新启用执行。
- `candidate/loopback-proxy.py.txt` 是原代理的窄源码后继，只加入严格的 `native-status {handle}` 和 `execute-native/collect-native {handle, confirm:true}` 分类。原已冻结、已部署的代理不在本次修改范围内。

## 尚未实现的交付部分

当前 `collect-native` 不执行回收，`can_collect` 保持 false。缺少实际受保护的产物和独立检查报告生产端，以及把原执行身份的可靠停止证明接回 Store 提交的完成路径。这是源码缺口，不只是运行环境尚未准入。

现有 `ProcessExecutor` 的主进程退出不证明执行域的全部写者停止。它不能产生 synthetic runner 的 `finished` 回执；既有 provider recovery 的 `stopped` 也不能冒充可提交状态。禁止通过手改 Store、提供一个成功布尔值或另起任务绕过这个缺口。

源码和隔离测试没有启动模型、网站或浏览器，没有刷新旧授权、重跑失败的 Linux recorder 槽或声明工程验收。随后另审了一次 Ubuntu 系统元数据读取，结果见下；它没有执行 Worker 或创建隔离域。源码、合成协议测试、真实 Ubuntu 执行和网站验收分别记录。

## 验证与审查

准确源码提交 `31e0140d3cf148158b65249c989ff88732c51a2d` 的 22 份文件获得[非作者限定 SOURCE GO](independent/REPORT.md)。两组隔离验证随后各完成作者运行和非作者独立复跑：

| 验证 | 每轮实际通过 | 组成 | 非作者证据 |
|---|---:|---|---|
| 页面协议与展示逻辑 | 117 独立用例 | 28 新增、89 回归；142 次评估中的重复 25 项不重复计数 | [JS 复跑](js-runtime/independent/REPORT.md) |
| Python 与代理 | 99 方法 | 24 新增原生任务、7 新增代理、68 回归 | [Python 复跑](python-runtime/independent/REPORT.md) |

两组每轮都通过 47 项预检，固定输入保持不变；原测试容器与 seed 已观察停止并取得删除返回，原派生镜像取得删除返回。没有新增的删除后 absence inspect，不扩大清理结论。每轮 20 条控制调用及 40 份原 stdout/stderr 均保留。原始账户路径只在公开副本脱敏，原始/公开哈希分列，私有原件不改写。

Python 验证实际操作隔离夹具内的 Git/Store/fork；原生调用、代理传输是模拟。JS 在缓存镜像内的固定 Node 上运行客户端及 DOM 夹具，没有启动真实浏览器。总计 216 个不同用例分别通过作者和独立轮次，不代表真实 Ubuntu 编程任务或完整网站通过。前端消费未来结果 DTO 的合成正例不证明后端已有结果生产者。

原始运行故障及清理证据继续保留在 [上轮运行记录](../linux-prepare-case-admission-20261207/runtime/README.md)。Issue #3 的 Advisor 评论 7475255380、7475257441 已前台读取：准备包与部分运行/清理的限定 GO 不扩展到 record、Gate、真实首单或完整网站。

## 真实 Ubuntu 只读核对与下一实现

原密钥认证尝试返回 255，脚本没有执行。核对历史后沿原密码认证方式，通过本地禁回显终端输入 Owner 已提供的凭据；未把凭据写入参数、环境或文件，也未修改认证配置。纠正后的原脚本仅执行一次，返回 0，stdout 4,640 字节、stderr 0。原失败和纠正记录分开保留。见[非作者实际核对](ubuntu-readonly/independent-result/REPORT.md)。

实际 `user@1000.service` 报告 `Delegate=yes` 和 `cpu memory pids`，但 `app.slice` 报告 `Delegate=no`，其 subtree control 只有 `memory pids`。该 slice 的 kill/freeze/procs 文件对现有用户可写；共享父服务的 kill/freeze 不可写。现有 bwrap 摘要与历史一致，系统 Python 实际指向 3.14。此次没有创建 cgroup、执行 namespace canary、启动 unit 或修改权限，不能把元数据升级为整 CLI 隔离通过。

下一实现继续原任务：只使用独占子域，入组核对之前不允许执行候选，不操作共享父域；补齐原停止记录、独立六用例结果生产，以及既有封存/恢复/受控提交接线。必须验证候选不能访问父 cgroup、控制记录和 DBus 等逃逸入口。当前页面的产物回收仍不可用，原验收条件保持开放。
