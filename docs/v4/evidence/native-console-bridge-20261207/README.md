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

本轮没有 SSH 到 Ubuntu，没有启动模型、网站或浏览器，没有刷新旧授权、重跑失败的 Linux recorder 槽或声明工程验收。源码、合成协议测试、真实 Ubuntu 执行和网站验收分别记录。

## 验证与审查

Python、页面行为和代理测试结果以对应固定输入清单、原始结果及非作者报告为准。准备好的测试不能记作通过；前端消费未来结果 DTO 的合成正例不能证明后端已有结果生产者。

原始运行故障及清理证据继续保留在 [上轮运行记录](../linux-prepare-case-admission-20261207/runtime/README.md)。Issue #3 的 Advisor 评论 7475255380、7475257441 已前台读取：准备包与部分运行/清理的限定 GO 不扩展到 record、Gate、真实首单或完整网站。
