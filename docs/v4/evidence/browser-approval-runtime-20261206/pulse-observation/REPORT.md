# 16:25 自然续做：只读分层核对

结论：原自然轮次选中 `wp303-browser-finite-approval` 并保存入队回执；原绑定会话确实
开始一个新 turn，收到唯一匹配 pulse 的 user 输入，随后存在身份一致的模型 ACK。
**broker 自身没有保存 `thread/queue/start` accepted 回执，不能把这次写成已证明的
原子空闲自动启动，也不能将 ACK 计为任务完成或 S15 通过。**

本次由 `native_readiness` 仅读取原 run、continuation、ACK、安装解析器及原绑定会话
JSONL。未调用 poll、原生 RPC、通知或 ACK；未修改缓存、预算、绑定和原 journal，
未新建会话。公开文件均为脱敏字段投影；线程、client、queue、turn 标识以哈希关联，
不发布原会话全文或私有授权。原件字节哈希见各投影和清单。

## 实际时间线（UTC）

| 时间 | 原始观察 | 证据 |
|---|---|---|
| 16:15:49.550 | 原会话上一 turn 的 task_complete | [原生相关行投影](NATIVE-RECEIPT.json) |
| 16:25:01.085187–16:25:18.480252 | 原 LaunchAgent 轮次读取 204 条评论，pending=0，审计无未处理/未分类角色；任务检查 observed，准确文档选中本有限任务 | [RUN.json](RUN.json) |
| 16:25:10.822657 | 保存本事件原 journal；queue/add 返回的 queued_id 已保存，slot=0 | [JOURNAL.json](JOURNAL.json) |
| 16:25:18.471 | 原绑定会话实际 task_started，记录新 turn | [NATIVE-RECEIPT.json](NATIVE-RECEIPT.json) |
| 16:25:18.484 | 同 turn 出现匹配事件的 user 输入；扫描该原会话快照仅一条；重建标准 input 的 SHA 与原 journal 完全一致 | [NATIVE-RECEIPT.json](NATIVE-RECEIPT.json) |
| 16:25:28.275923 | 模型 ACK 记录；event/client/thread/input 四项与 journal 匹配，completed=false | [ACK.json](ACK.json) |

任务权威 HEAD 为 `6c498af6cd3f8de2d39bd5599a01e24e94a4aa9d`，文档 SHA256 为
`f379a22815ac31f0f19a011fb9ec708df1637440f8034b50c505450be32ec458`。
`activation_blockers=[]`。这里使用 `work_state.source_head`；不把 run 里另一条旧
`remote_head` 字段混当本次任务权威版本。当前同 item 仅发现这一份原 continuation journal，
没有为了验证去重另写事件；“唯一”只针对本次读到的保存快照。

## 必须保留的机制区别

安装 `continuation.py` 第 303、332 行在入队前检查原 thread 为 idle；305、333 行检查
当时 queue 为空。结合上一 turn 已结束及本事件确实保存 queue/add 回执，可以支持
“通过了源码规定的入队前空闲检查”。原 run 没有保存这些 RPC 的逐次原始状态值，
不能将此推导描述成无竞争窗口的状态快照。

本轮 `continuation.state=queued`，原 reason 为 `other queue entries take precedence`，
原 journal 亦停在 queued，没有 turn_id。第 363 行产生该 reason 的条件是
`len(rows)!=1 OR queued_id 不匹配`，因此也包括 queue 已为空的情形；该文字本身
**不能证明当时实际有另一条竞争消息**。本轮未到第 375–377 行的显式 start_intent /
queue/start / accepted 保存路径。原生 turn 的真实出现不能补造这份 broker 回执，
现有记录也不足以归因具体是谁/哪一原生机制开始了 turn。

保存的原生输入及身份一致 ACK 已证实实际投递和模型接收，强于单独的 queue/add。
但有限授权浏览器任务的源码、实际测试、独立复跑与交付结果应由后续证据另行绑定。
本报告既不覆盖它们，也不关闭原自然交付、额度恢复或完整 Lite/S15 门禁。

精确结论及零操作计数见 [REVIEW.json](REVIEW.json)。
