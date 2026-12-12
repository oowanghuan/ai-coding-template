# 原生任务完成链：停止接线与固定检查程序

继续原 `wp303-native-first-delivery`。本段补充真实 Ubuntu 编程任务完成后所需的执行停止和独立检查源码；不把原合成网站、216 项合同验证或只读机器盘点升级为原生交付。

## 本段实现范围

- `framework/adapters/native_cgroup.py`：固定的原调用绑定、独占子域、释放前入组核对及原身份停止记录；控制范围不包括共享父域。
- 原 `ProcessExecutor` 和 `UbuntuNativeLauncher` 的可选固定接线：默认行为不激活新边界；超时、撤权或包装进程丢失时保留原未知状态，不重新派发任务。
- `framework/quality/expense_checker.py`：固定六用例独立 oracle、原调用/检查点/产物绑定、真实 bwrap 调用的源码与原始输出保全。候选视图不包含完整 oracle、控制记录和其他用例。

## 尚未成立的结论

新增源码和准备测试尚不代表实际 Ubuntu 执行准入。独占子域为空及已移除仍不能证明候选无法迁出、没有其他写者或外部效果；缺少原子进程等待记录的外部止损不能伪造完整停止证明。

检查报告不签认 Store 工程验收。可信封存、独立运行边界、受控提交和真实页面闭环仍需完成，`collect-native` 保持禁用。没有据此启动网站、模型、容器、SSH 或 checker，也没有更改权限、费用或原授权期限。

## 独立审查记录

第一轮 checker 静态审查为 REVISE：异常清理可能跳过原始日志返回；原绑定测试没有覆盖执行器真实六字段字节格式；检查点 epoch/token 存在布尔值与整数混同。[第二轮独立审查](checker-review/r2/REPORT.md)确认三项源码修复闭合，限定 SOURCE GO；23 项准备测试尚未执行。[第一轮原结论](checker-review/r1/REPORT.md)保留。

执行停止接线的[第一轮审查](domain-review/r1/REPORT.md)另发现：原执行器已捕获输出后，停止异常会绕开正常日志落盘路径。修订增加原调用名下的独占 partial 文件，分别记录两路已捕获字节、落盘哈希和失败；不覆盖原日志，不重复启动八秒停止预算，也不把 partial 当完整结果。[第二轮准确源码复审](domain-review/r2/REPORT.md)确认修复闭合，限定 SOURCE GO。该部分有 53 项准备测试，尚未执行。

原九文件的[准确来源清单](SOURCE-MANIFEST.json)列出源码审查时的 76 项准备测试；两组独立结论各绑定自己的准确文件。释放屏障只保证合法 release 前 EOF/失败不会启动候选，不宣称合法释放后父进程死亡可抹去已经发生的执行。后续修订及实际运行结果见下，不追改原清单和报告。

## Advisor 汇总状态修订 R3

上述 76 项和 R2 报告保留为 `9089e31` 的历史源码范围。Advisor 7477743072 发现：第六项不可核验仍被计入六条 outcomes，原汇总因此标为 observed。没有实际运行或虚假 Store 验收，但 CLI 的摘要不能区分末项明确失败和不可核验。

R3 令任一 unverifiable 保持 incomplete；六项均有确定结论时仍为 observed。新增同一夹具下的末项 failed/unverifiable 对照，两者均为 5/6，摘要状态不同，原始逐项记录和 engineering_accepted=false 保留。[R3 准确独立源码审查](checker-review/r3/REPORT.md)限定 GO，三份文件摘要在相邻 review.json；源码审查时 checker 24 项、域接线 53 项均未运行，新增合计 77 项。

准确隔离验证包随后实际运行：首轮 103 通过、37 个旧夹具路径错误；仅修正四个测试文件的解释器路径后，77 项新增与 63 项回归在作者和非作者轮次分别 140/140 通过。原失败、原始输出和独立核对均保留，见[运行证据](runtime/README.md)。这不包含真实 bwrap/cgroup/CLI 或网站验收。

下一步补原调用、检查点与固定 checker 输入的可信捕获接线，继续既有恢复和受控提交路径。原任务保持 `in_progress`，不另造工作包或重置预算。

## Advisor 复核与八输入来源核对（2026-12-07）

[7479216219](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7479216219)
对 `83929b8` / 受测源码 `d284ea9` 给出限定 GO：关闭汇总问题，确认本版140项隔离验证。
没有新增执行，也没有把历史216项扩大到本版。以下是对该受测源码的静态来源核对，
不是已经取得真实首单的八份文件，也不是新的运行准入。

`expense_checker.load_manifest` 实际读取的是一份 manifest 加七份被引用文件：

| 固定输入 | 现有消费者核对 | 可信捕获端仍需完成的连接 |
|---|---|---|
| `expense-check.json` | 外部传入摘要、固定格式、原调用/Assignment/workspace/checkpoint标识、工具与oracle pin | 从原bootstrap的claim/start/launch回执派生；外部审核者固定摘要，不能由浏览器提供 |
| `subject/expense_summary.py` | 文件摘要与原checkpoint中根文件的摘要、长度相符 | 只从完整校验过的原快照提取；提前执行Store的65536字节上限，不能沿用checker的1MiB读取上限 |
| `acceptance-cases.json` | 固定 `ff1a764b…` 摘要及六个用例ID | 保留独立oracle原字节，不能从候选stdout生成预期 |
| `source-receipt.json` | 原invocation/binding/intent/authority与域观察一致 | 回接原cgroup记录和调用日志；保留`writer_stop_confirmed=false`，不能改写成恢复证明 |
| `domain-review.json` | 只核对manifest引用的文件摘要 | 外部准入方须认证评审来源、准确checker与运行边界；文件哈希本身不证明授权 |
| `checkpoint.json` | 原Assignment、epoch/token及根产物条目 | 沿`preserve_invocation`、`load_snapshot`和`check_workspace_snapshot`保全完整快照、dirty/untracked上下文及原stdout/stderr引用 |
| `checkpoint-record.json` | 原checkpoint ID、Assignment及唯一uncommitted位置/摘要 | 从原Store记录及其保全提交回执取值，不能只拼一个结构相同的对象 |
| `binding.json` | 六字段canonical字节、摘要和原workspace路径 | 导出原ProcessExecutor描述符，保留无末尾换行的原哈希格式，不能改绑另一次执行 |

当前 `ConsoleNativeExecution.collect` 明确拒绝；源码尚未将这些来源组装成真实输入。
`_record` 已核对原claim/start/launch与调用，后续捕获应沿这条来源链写原intent，
不另建任务或执行器。任何部分写入或未知结果都须保留原操作身份。

提交的状态断点也已核对：`preserve_invocation` 保全后原Assignment撤销；
`RecoveryController` 要求独立的 `sealed_and_stopped` / `confirmed_absent` 证据，
普通域观察不满足它。恢复后旧Assignment仍不可提交；必须在原授权仍有效时取得更高fence，
沿 `prepare_handoff` 恢复原封存字节，才可调用要求active Assignment的 `Store.submit`。
该提交仍返回 `accepted:false`。这些是已有源码的约束，可信捕获、真实停止、独立Gate及S12/S15仍待实现或验收。

## 捕获源码后续交付

上述核对之后，`a5ae964` 已实际实现原调用/检查点到八输入的可信捕获，
见[捕获源码与准确独立审查](capture/README.md)。五文件获限定SOURCE GO，26项准备测试仍NOT_RUN。
原先“尚未接线”是`acad68f`时点的记录，不覆盖这一后续源码进展；真实停止、检查与受控提交仍未验收。
