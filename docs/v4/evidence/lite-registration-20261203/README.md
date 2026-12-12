# WP-303：把已核对的文案草稿登记为 planned 工作包

本切片连接已提交的三字段草稿与原 Store，仍然只到 **planned 登记**。
它不是授权、ready、claim、真实 Worker 启动、完整 S12 或 Lite Alpha 验收。
作者为 `lite_journey`；下列实跑都是作者测试，非作者复核另记。

## 实际变化与边界

原 `scripts/v4_local.py` 增加 `register-document-task` 动作，复用原
`Store.change` 的 operation 记录、锁、revision、完整状态指纹 CAS 和原子提交。
没有另建入口、数据库或 PMO。已安装 Lite 项目的原受信 controller 提交原草稿，
新动作只追加完全重算一致的 planned 工作包及本次 operation 回执，不导入整个
外部 snapshot，不创建授权，不填执行者/评审者，不变更预算或其他任务。
GOAL/REQ 标签仍是草稿引用，不由本动作创建对应实体。

先检查原 operation，再处理新请求：同一 operation/intent 的重试返回原回执，
不因草稿旧 revision 再次追加；相同 operation 携带不同 intent 拒绝。不同 operation
也不能重复登记同一 WP ID。新操作要求准确 revision 与完整权威指纹；所有 Git、
guide、scope 和草稿重核在锁外执行，最后重新加锁做原 CAS。注册不调用租约过期
清理，避免一个文案追加顺便改变其他 assignment 或 unknown 状态。

草稿预览仍可以展示脏文档，但此第一登记切片要求允许范围对应干净的 Git HEAD
和 index。已修改、删除、已有未跟踪文件、staged 差异或未合并 index 均拒绝；
原本不存在且 Git/index 均不存在的新目标可以登记，且不创建目录或文件。
末次核对再次检查实际内容、父链、mode、单链接、index、HEAD；这些是文件观察，
不是持久文件封印或执行权限。后续真正执行仍需独立核对其时刻的边界与输入。

与旧任务正在创建/启动/运行/unknown 的 workspace，或旧 run/checkpoint 中未知
效果范围重叠时保守拒绝；保留旧记录，不能换 WP ID 绕过对账。不重叠的草稿允许
登记且旧 unknown 原样保留。这不是全局调度门禁扩展，也不证明所有外部效果已解决。
原路径、模板、guide、medium/unconfirmed 风险建议与授权阻塞全部沿用冻结入口。

`actor` 必须属于原 owner principals，但它只是受信 controller 传入的标识，
不是操作系统认证；本 API 不授予不受信调用者或任意 root 的宿主权限。
该候选尚未提升到带凭证宿主；实际 CLI 子进程仅在 A01 夹具内运行：

```text
python scripts/v4_local.py register-document-task \
  --root <existing-Lite-project> --actor <existing-owner-principal> \
  --input <checked-draft.json> --expected-revision <draft-revision> \
  --operation-id <stable-operation-id>
```

## 作者测试与冻结证据

| 轮次 | 结果 | 说明 |
|---|---|---|
| [缺失动作反例](missing-action-red/stderr.log) | 13 方法，1 failure / 18 error 子记录，exit 1 | 原 CLI/API 没有登记动作；保留真实失败，不能视为现实现回归 |
| [首版](initial-13/stderr.log) | 13 方法通过 | 中间实现，非最终验收 |
| [最终相关回归](final/stderr.log) | 56 方法，53 通过，3 skip，exit 0 | 最终登记 16 + 冻结草稿 14 + 原 Store 26；不是 56 项全部通过 |
| [原 Store 并发补验](concurrency/stderr.log) | 23 方法全部通过，0 skip，exit 0 | 同一冻结输入的 claim/dispatch/restore 慢文件路径及 recover-prepared 并发 |

三项 skip 来自原 Store 的嵌套 Seatbelt 限制：完整 runner delivery、宿主沙箱
独立拒绝测试及双 runner delivery。它们没有被本轮假装通过。专项覆盖原 CLI
实际调用、追加后原执行权字段不变、原 operation 重放、提交后回执丢失恢复、
重复 ID、外部 actor、旧/布尔 revision、伪造授权/证据/风险/草稿、脏及 staged
scope、新目标、重叠未知效果、同 revision 权威变化、并发 revision 更新，以及
末次草稿读取后的文件变更。锁外验证反例实际用非阻塞 flock 取得原锁后写入
测试冲突，确认最终 CAS 不覆盖该更新。

原 Store 并发补验独立运行于另一新 T/C，同样 67 个源码输入逐项一致。覆盖慢
claim/dispatch/restore/prepared 恢复期间独立 Worker 继续运行、真实撤销及时生效、
同 operation 并发只提交一次、不同请求/未升 revision 变化不能覆盖、恢复过程中
租约/授权过期拒绝，以及 run-begin 与恢复竞争。它使用固定合成进程，没有真实
供应商；[结果与输入](concurrency/result.json)保留准确时间和冻结指纹。

每轮 10 项 A01 canary 通过：冻结 T 只读、空 C 可写、C 根不可 unlink、父级
读写/硬链接/网络/其他进程信息拒绝，环境不含凭证。所有候选导入与 Git/CLI
子进程均在固定隔离域内；宿主仅标准库复制与记录。没有供应商调用、模型费用、
发布、合并或通知预算变化。

[最终输入核对](final/input-check.json)记录 67 个源码输入与原冻结 112 个依赖
逐项匹配；源码和冻结副本前后未变。[最终结果](final/result.json)记录真实起止
时间、控制文件与原日志指纹。原件保存在既有 broker 的
`wp303-evidence/lite-registration-20261203/`。公开日志仅替换私有路径；结果中的
raw 日志指纹校验原件，不校验脱敏副本。原 harness 的 scope 字符串沿用历史
描述，公开摘要已按真实测试选择说明；原件不覆盖。

运行时源码尚未提交，`repository_head_at_run` 是运行时 HEAD，不是受测候选
提交；提交后须按输入清单逐 blob 绑定。冻结源为 `store.py`、新增
`task_registration.py`、原 `v4_local.py` 与新增 16 方法测试，准确 SHA-256
均在 `final/result.json` 的 `source_inputs` 中。既有三字段源/测试没有修改。

## 下一依赖

需要非作者独立工程复核，并按准确提交送 Advisor。planned 登记完成后，仍需
原授权与风险确认流程、准确 launcher 准入、真实 Codex/Claude Worker、额度
停止恢复、全部写者停止与未知效果对账、跨机器接管及一次逻辑交付。不能从本
组件测试推导完整 S12 或 Alpha 已交付。

提交后已将作者最终、并发组与非作者各67个输入逐blob绑定到实现
`659790e887f54af2b651b638a324abfa30e28445`：
[作者](final/commit-binding.json)、[并发](concurrency/commit-binding.json)、
[非作者](independent/commit-binding.json)。独立结论只覆盖planned登记组件。
