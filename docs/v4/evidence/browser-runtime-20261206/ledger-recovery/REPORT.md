# 台账生命周期映射：独立只读诊断

结论：`58f6b7b848b34c80c665d27f533e7529d15ae331` 对三个已完成有限条目的字段修正，
符合现有安装解析器及原准确版本的限定签认。**此结论不是自然续做恢复验收。**
Reviewer `native_readiness` 未编辑该台账修复，仅读取安装源码、原运行 JSON、已缓存的
Issue 评论及准确 Git 对象；没有调用 poll、通知、ACK、安装解析器或修改缓存/预算。
Reviewer 曾编写本项目其他源码，本报告的非作者范围仅为这次台账字段修复。

## 已发生的自然错误

| 原自然轮次（UTC） | work_state | continuation | 原结果指纹 |
|---|---|---|---|
| 2026-12-06 14:55 | unavailable | error_or_unknown | [原结果投影及 SHA](20261206T145504129348Z.json) |
| 2026-12-06 15:10 | unavailable | error_or_unknown | [原结果投影及 SHA](20261206T151004280491Z.json) |
| 2026-12-06 15:25 | unavailable | error_or_unknown | [原结果投影及 SHA](20261206T152502086473Z.json) |
| 2026-12-06 15:40 | unavailable | error_or_unknown | [原结果投影及 SHA](20261206T154005715104Z.json) |

四份原记录的 trigger 均为原 `com.ai-coding-template.v4.project-lead`，总状态为 waiting，
上述两条路径均报告 `invalid canonical lifecycle`。最近一轮实际开始于
15:40:05.716409，结束于 15:40:16.972010 UTC。没有以新轮询重现错误。
这些是原调度轮次的保存记录；本报告没有额外监控 LaunchAgent 进程。

公开文件是有限字段投影，不是完整原 journal。原件仍在私有 broker 的 `runs/`，
[清单](FILE-MANIFEST.json)分别保存原字节及公开投影哈希，不发布原评论输入或私有授权。

## 拒绝路径与最小修正

安装 `continuation.py` SHA256 为
`27562c19ae78f6e85f9c99c425bb8133dd771de00cf6766fca83b250b1273bcf`。
`poll.py:417` 调用 `inspect_work`；后者在 `continuation.py:215` 读取准确远端文档并调用
`plan_from`，解析异常在 232–233 行变为 unavailable。续做路径在 190 行同样先解析计划。

- 第 144 行允许投影 `status=done`，第 157 行的 canonical state 列表不含 `done`；
  第 159 行明确要求完成项 state 为 accepted 或 closed。原三个条目都误用 state=done，
  顺序上首先在 `wp301-m5-boundary-remediation-source` 被拒。
- 第 154 行只接受条目父范围引用 OD-09 或 OD-10。原 Bridge16 使用 OD-12，因前面状态
  错误先抛出而被遮蔽；若仅修状态，随后仍会被此检查拒绝。这一第二拒绝是源码推导，
  没有伪称另一次实际轮询已经观察到它。

三个条目保持 status=done，将 state 改为 accepted，各自仅覆盖原有限交付：

| 有限条目 | 原签认依据 | 被接受的范围 |
|---|---|---|
| M5 boundary remediation source | [Advisor 7436536375](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7436536375)，8160eb7 | 固定方案可提交一次诊断裁定；不是隔离修复已生效 |
| Bridge deadline source | [Advisor 7455273058](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7455273058)，c9bd60f | 响应等待及 unknown 保全源码 |
| Bridge16 Node validation | [Advisor 7459110112](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7459110112)，70845f5 | 原 16 项在指定 Node/Linux ARM64 域的作者与非作者运行证据 |

Bridge16 的 `authorization_ref` 改为既有产品父范围 OD-09；修复后的 next_action 明确保留
真正的测试/环境授权 OD-12，progress 亦保留 OD12 执行记录。这不追溯改写执行授权来源，
不为未来容器/浏览器/供应商执行新增许可，也不使整个 WP-301/303、Alpha 或 S15 变为 accepted。
完整映射及准确文档指纹见 [REVIEW.json](REVIEW.json)。

## 验证限度

Lead 的[手动只读解析记录](../ledger-parser-check.json)证明修正三个字段时的 **19 条**
片段由失败转为 accepted；其文档哈希与后来新增浏览器条目后的 **20 条**最终提交不同。
本报告独立读取最终提交的 20 条 JSON 并核对修正，不将上述 19 条记录冒充最终 20 条的
准确解析实跑，也未再次调用安装解析器。后续自然轮次还须证明能读取修复后的远端文档，
并分别记录任务检查、排队、模型 ACK、实际处理及交付，不能用手动解析通过替代它们。

## 15:55 自然轮次追加核对

以上“尚未观察自然恢复”为追加前的时间点记录。随后只读核对原调度自然产生的
[15:55 结果投影](20261206T155505091434Z.json)：开始 15:55:05.091957，结束
15:55:21.065826 UTC，原 LaunchAgent trigger 未变。`work_state=observed`，准确远端
HEAD 为 `58f6b7b848b34c80c665d27f533e7529d15ae331`，文档 SHA256 为
`d0978525ce50307a1c99c86f1e83306a2c363fc378b8e08f608765369180f4fb`，与本报告静态核对
的最终 20 条文档完全一致。任务投影为 1 ready（原 browser-registration-runtime）、
15 done、4 blocked，`activation_blockers=[]`；没有延续此前的解析错误。

**现已证明准确远端文档的自然任务检查恢复。** continuation 的实际结果是
`deferred: existing thread active; no queue writes`：前台线程忙碌，未写新队列。
这不是空闲自动激活、模型实收 ACK、无人干预交付或 S15 通过，也不关闭原四个阻塞。
Reviewer 没有调用 poll 或写通知/ACK/缓存；原四份失败投影逐哈希确认保持不变。
