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
