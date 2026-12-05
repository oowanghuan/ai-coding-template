# WP-303 planned 登记：非作者工程复核

复核者为 `broker_independent`，实现作者为 `lite_journey`。本轮没有发现阻断当前
**planned 文案任务登记切片**的问题。结论限于下列准确冻结输入、静态审查和
A01 合成测试；不代表真实 Worker 准入、完整 S12、Lite Alpha 或宿主部署 GO。

## 冻结输入与实际执行

| 文件 | SHA-256 |
|---|---|
| `framework/local/store.py` | `7d30e87fc4fb4199c5cfaf72c3a9ea7d297ca923482ddcf3b5a1c6fe0a20c1e9` |
| `framework/local/task_registration.py` | `ebbfedcbb6cbf7443fd59117a86c062c13fcc5ea469786b070869506cb9b6504` |
| `scripts/v4_local.py` | `d7e6ba8bb695fc1f43327f35cb22d1ecd6c91e6621e19ecb243aaca9974981f1` |
| `tests/local/test_task_registration.py` | `b225aa3ebd07803d53e1741d61ec3597186ac00b475184ba500a410f2455a742` |

独立复制既有固定 `regression.py` 外壳，仅改独立输出目录、准确 scope 描述，并在
隔离 wrapper 内加入六个独立反例。2026-12-03 **02:30:56–02:33:08 SGT**
（UTC 2026-12-02 18:30:56.453591–18:33:08.578831），全新 T/C 实跑：

- 原登记 16 + 原入口 14 + Store 26 = **56 方法，53 通过、3 原有 skip**。
- [独立反例](probes.py.txt) **6 方法全部通过**，不是重复继承作者方法计数。
- **10 项 A01 canary 通过**；冻结 T 只读、C 可写且根不可删除，保护路径读写/
  硬链接/网络/其他进程信息被拒绝；候选环境无凭证。
- [输入核对](input-check.json)：67 个源码输入与作者最终证据逐项一致，112 个
  依赖与原 `stopped-validation/run-hihcn6ef` 冻结依赖逐项一致；源码与冻结副本
  前后均未改变。候选导入、CLI、Git 子进程只在 Seatbelt 内执行。

3 个 skip 是原 Store 的完整 runner delivery、宿主沙箱独立拒绝测试及双 runner
交付在嵌套 Seatbelt 内的原限制，未声称通过。作者另跑的 23 个旧并发方法不算
本轮独立运行结果。[原始测试输出脱敏副本](stderr.txt)与[结构化结果](result.json)
保留实际结果；原日志与固定外壳留在既有私有目录
`wp303-evidence/lite-registration-20261203/independent/run-vasw8qp1/T`。
`result.json` 的日志哈希对应私有原件，不是替换路径后的公开副本。
运行时 HEAD 不是候选提交；根会话提交后仍须按清单逐 blob 绑定。

## 独立反例

1. 成功提交后删除 scope 文件，原 operation 仍直接返回原回执；用失败哨兵证明
   没有重新调用登记验证，也没有改写 state。
2. 在锁外末次文件验证中真实重入同 operation 的 Store 登记，内层先提交；外层
   返回该原回执，最终只有一个追加任务及一次 revision 增长。
3. 同一时点另一份有效草稿用相同 operation 抢先提交；外层准确拒绝 different
   intent，保留已提交任务与回执，没有覆盖竞争结果。
4. 末次草稿读取之后给范围内文件增加硬链接，最终文件核验拒绝，state 不变。
5. 原本不存在的目标父目录在末次草稿读取后变成 symlink，最终路径核验拒绝，
   state 不变，也没有在链接目标生成文件。
6. 成功提交后换 actor 重放原 operation，被意图指纹拒绝，原 state 字节不变。

并发反例使用确定性重入插入交错，检验原锁可重取及最终 operation/CAS 分支；
它不冒充跨机器、真实并行进程或崩溃重启验证。

## 静态复核与限制

新动作复用原 `Store.change`、operation、锁和原子提交；只追加重算一致的
planned 工作包及回执/两处 revision，跳过 `_expire`，不因文案登记清理旧
assignment、补预算或赋予 execution 权限。原授权/风险阻塞及未确认字段沿用
已审入口。旧 workspace 的 creating/launching/running/unknown 状态、run 未知
操作及当前 checkpoint 未知操作与新范围重叠时拒绝，不靠换任务 ID 绕过。
旧未知效果位于独立范围时，登记不会解决或清除它们。

原 operation 在新请求的 actor/上下文/文件验证前优先对账，但 action、完整
payload、actor 不同不能复用；有效整数 expected revision 仍是 API 输入要求。
新请求的 Git、guide、范围、完整草稿核验在共享锁外；最后重取锁，对 revision
和完整状态指纹做 CAS，不覆盖同 revision 的状态变更或其他提交。

`actor` 是既有受信 controller 提供的标识，不是操作系统身份认证。登记要求
范围对应干净 HEAD/index；已有脏/未跟踪输入只可预览，新缺失目标可登记但不
生成文件。末次文件核验是观察，不是永久文件封印；登记完成之后仍不能跳过
未来执行时的输入、授权及 launcher 边界核验。

本轮未修改生产 broker、Session、预算、账本、通知 ACK 或 GitHub；无真实供应商、
费用、合并或发布。该组件属于原 OD-09 研发，与 Issue #14 建议评估分开。
