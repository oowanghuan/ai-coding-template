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

当前九文件的[准确来源清单](SOURCE-MANIFEST.json)共列 76 项准备测试，均未运行；两组独立结论各绑定自己的准确文件。释放屏障只保证合法 release 前 EOF/失败不会启动候选，不宣称合法释放后父进程死亡可抹去已经发生的执行。

## Advisor 汇总状态修订 R3

上述 76 项和 R2 报告保留为 `9089e31` 的历史源码范围。Advisor 7477743072 发现：第六项不可核验仍被计入六条 outcomes，原汇总因此标为 observed。没有实际运行或虚假 Store 验收，但 CLI 的摘要不能区分末项明确失败和不可核验。

R3 令任一 unverifiable 保持 incomplete；六项均有确定结论时仍为 observed。新增同一夹具下的末项 failed/unverifiable 对照，两者均为 5/6，摘要状态不同，原始逐项记录和 engineering_accepted=false 保留。[R3 准确独立源码审查](checker-review/r3/REPORT.md)限定 GO，三份文件摘要在相邻 review.json；checker 现有 24 项 prepared/NOT_RUN，域接线 53 项未改，新增合计 77 项。

下一步在既有隔离验证机制下冻结这 77 项与 63 项受影响的原执行器/控制台回归输入，经准确测试包与运行边界独立审查后再执行。真实 bwrap/cgroup/CLI 及网站均不属于这些模拟合同测试。随后继续原检查点封存、受控提交和真实端到端路径；原任务保持 `in_progress`，不另造工作包或重置预算。
