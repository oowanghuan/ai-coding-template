# WP-303 文案授权入口：非作者工程复核

复核者为 `authorization_acceptance`，实现作者为 `authorization_path`。本轮在准确
冻结输入及下列隔离实跑范围内未发现阻断问题；结论仅覆盖受信 Owner controller
将既有文案登记绑定到一次有限授权的组件，不是实际身份认证、供应商准入、完整
S12/Lite Alpha 或宿主部署批准。复核者未修改实现文件。

## 输入与执行

实现提交：`07fe5c55cf2a0372559eb4ccdf6efb0387d5729d`。运行开始时 HEAD 仍为旧文档
提交，随后逐 blob 比较确认全部 69 冻结源码输入与上述实现提交匹配；不得把启动
记录中的旧 HEAD 当作候选版本。详见 [commit-binding.json](commit-binding.json)。

| 文件 | SHA-256 |
|---|---|
| `framework/local/task_authorization.py` | `6b5b86673d7f5645067d965c4c7b3d3e1ec90755fed733b1dc828d270301886b` |
| `framework/local/store.py` | `4733dd8bde188e4d660d2db7bbb5b5834be98681ad1fe360f17387f3a21393cc` |
| `scripts/v4_local.py` | `60e1ee09e57488b0a77daa061b965cc6931610918838dedd210abd2f8235bf0a` |
| `tests/local/test_task_authorization.py` | `9bb86bc2feef48985818e490862e8048d072687c6e8661cba8a0322990625b77` |

复用上一登记切片的非作者固定外壳，只改输出目录、被测方法组和独立反例。在全新
只读 T 与可写 C 内经 Seatbelt 执行；宿主仅运行标准库编排，没有导入候选。
实际时段 **2026-12-03 08:04:48.929–08:08:12.360 新加坡**
（UTC 00:04:48.928573–00:08:12.359519），观察到 exit 0：

- 新授权 17 + 原登记 16 + 原草稿 14 + Store 26 = **73 方法，70 通过、3 跳过**。
- 另行编写的 **6 个独立反例全部通过**，与上一行分列。
- **10 项 A01 canary 全通过**：T 和源码写入拒绝、保护区硬链接拒绝、C 根删除
  拒绝、外部读写/网络/其他进程信息拒绝、候选无凭证环境。
- [输入核对](input-check.json)：69 源码输入与作者最终运行逐项一致，112 依赖
  与作者最终运行一致；源码与冻结副本前后均未改变。

3 个跳过均为旧 Store 的嵌套 Seatbelt 限制：完整 runner delivery、宿主沙箱
独立拒绝测试和双 runner 交付，未声称通过。父会话另跑的 23 个旧并发方法不算
本次非作者独立运行结果。

[result.json](result.json)、[stdout.log](stdout.log)、[stderr.log](stderr.log)
为脱敏副本。`logs` / `raw_logs_sha256` 对应私有原件，不是替换路径后的公开日志。
[harness.py.txt](harness.py.txt) 是审计副本，带路径占位符，不是可在宿主直接
执行候选的入口。原始外壳与全部运行原件保存在既有私有证据目录
`wp303-evidence/lite-authorization-20261203/independent/run-dm5uaj33/T`。

## 六个独立反例

[probes.py.txt](probes.py.txt) 随 wrapper 冻结并由 controls 哈希绑定：

1. 已授权后将授权撤销、项目暂停，再用原 operation 重放：只返回原历史回执，
   不再调用授权实现、不恢复权限、不改状态字节。
2. 锁外来源核验期间，以同一 operation/intent 真实重入 Store 并提交：外层返回
   原回执，最终只有一份授权和一次 revision 增长。
3. 同一时点另一份有效 decision_ref 以同 operation 抢先提交：外层以不同 intent
   拒绝，保留赢家的准确授权和回执。
4. 在第二次来源检查入口增加作用域文件硬链接：实际末次文件核验拒绝，状态不变。
   注入发生在检查之前，不把检查完成后的观察窗口误称为文件封印能力。
5. 文案登记之后，另一任务出现重叠 unknown 执行域且旧认领已撤销：授权拒绝，
   不能仅依赖早先登记时没有冲突的事实。
6. unknown 位于独立范围：本次授权可追加，但旧工作区、认领、工作包和授权全部
   保持，不清理或伪装解决旧任务。

并发反例采用确定性 Store 重入交错，覆盖锁可重入与最终 operation/CAS 分支；
它不是跨机器并发、宿主崩溃或真实供应商停止证明。

## 静态结论与边界

新动作复用原 Store operation 与原子提交。请求核对原登记 operation 的 intent、
actor、result 和完整初始 WP；准确 WP 指纹/revision、decision_ref、有限 expiry、
已登记环境和 medium 确认不可省略。授权范围由原 WP 生成，不从任意扩权字段导入；
不降低风险、不删其他阻塞、不创建 Worker 或 Assignment，不修改项目预算。

来源文件检查在共享锁外，最终重取锁核对完整状态指纹与 revision，并重查 expiry。
授权动作跳过旧租约自动清理；回执重放不重新授权。暂停、unknown/exhausted 预算、
错误环境和重叠未决效果保持拒绝。组件只把原始授权阻塞移除并保持 planned，后续
claim/start 仍需要原实时准入条件。文件检查是观察，不是 sealed 执行域。

actor 和 decision_ref 来自受信 controller，它们不是 OS 身份或外部批准认证。
fixture 内明确设置 available 预算仅用于合成项目，不批准本项目自动研发续期。
本轮没有真实供应商、认证操作、费用、生产 broker 变更、部署、合入或发布。
