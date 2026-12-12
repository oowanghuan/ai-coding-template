# Worker setup：回执格式导致的自然续做阻塞

**原自然轮询发现了 ready 任务，但两条已处理意见没有被消费者识别为已闭环。** 这不是源码任务缺少授权，也不是 Linux 运行隔离构成其前置依赖。本报告仅核现存记录；没有手动 poll、重投、ACK、预算或 broker 代码修改。

## 原始自然证据

[11 轮原结果投影](natural-runs.json)保留每份 result/input 的原 SHA256。2026-12-06 18:10–20:25 UTC 的十轮均读取 208 条评论，`pending=2`，`activation_blockers=[]`；20:40 读取 209 条，`pending=3`，另报告读取指纹需要对账。每轮准确任务 HEAD 为 `003c4a7c355d967e31c32b20a4b8104e32d0f7c6`，17 done / 4 blocked / 1 ready，ready 为 `wp303-worker-setup-preflight-source`。

实际 continuation 均为 `deferred / Advisor/Owner events first`。消费者在进入续做会话、冷却和预算检查前即返回，不能用这些记录证明后面条件通过或失败。目标项无原 continuation journal，原检查点明确源码尚未实现。Owner 前台要求的 Ubuntu 安装、登录、负载与 CLI 测试属于另一工作线，不计为本源码项认领、实现或无新评论自然触发。

## 已处理意见为何仍 pending

[评论前缀、marker 和全文哈希](receipt-shape.json)对应：

- [7460943493](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7460943493) 使用“请复核”角色，正文处理了 7460828804，但没有准确原 event marker。安装消费者要求请求类评论明确携带该 marker，不能仅凭正文引用推断旧意见闭环。
- [7462146028](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7462146028) 处理了 7461807746，但“处理结果”不在原消费者角色集合中，自定义 marker 也不是规范 event 回执。

安装 `poll.py` 的 `RECEIPT_ROLES`、`receipt_parts`、`review_selection` 保守解析这些位置；`continuation.py` 在 `pending_advisor` 时先返回。源码哈希已保留。原 `review_audit.unhandled=[]` 只表示没有另一类未链接评审，不表示 pending 为空。旧意见均已有实际 ACK；ACK 不等同公开处理被消费者认可。

## 已发生的前台修复

Project Lead 发布规范[意见处理回执 7464648786](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7464648786)，角色开头后紧跟两条旧意见与本次 Advisor 7464440508 的准确原 event markers，引用原处理，不改旧评论或重做测试。

[前台回读记录](foreground-readback.json)：20:47:21 UTC 完整读取 210 条，原 209 条 body/author 均未变，仅新增该回执；原安装纯解析器得到 pending=0、audit 两数组为空。Project Lead 沿原锁更新读取指纹；本报告独立比较前后配置，唯一变化为 `owner_ledger_sha256`，预算、期限、授权和其他配置未变。原指纹为 208 条输入的值；20:40 新意见已使它失配。旧的 11/29 独立缓存文件不是当前消费者读取指纹的依据。

此处为前台修复和只读解析证据，不将其混称自然运行。

## 20:55 原自然轮次已验证恢复

[原自然恢复投影](natural-recovery-2055.json)：原 LaunchAgent 于 20:55:06.084653–20:55:21.269680 UTC 完成本轮，读取 210 条；与此前前台完整输入逐项比较无新评论、无 body/author 变化。实际 `pending=0`、audit 两数组为空、`activation_blockers=[]`，准确 HEAD 仍为 `003c4a7`，原任务仍 ready。

continuation 实际结果是 **`deferred / existing thread active; no queue writes`**。因此旧意见回执及读取指纹阻塞已在原自然轮次解除，忙会话保护生效；这不是目标任务的空闲启动、投递、模型 ACK、认领或交付。没有人工触发 poll、通知、ACK；原 11 轮失败闭环观察未覆盖或改判。

## 保留的限制

原 6 份 broker operation 均 published，检查点未知外部写入为空；原其他 14 份 continuation 保持 queued 且身份匹配 ACK，不补写 start accepted/completed。既有 LaunchAgent 的 10/25/40/55 日程仍加载；轮次之间 not running 不能解释为已卸载。原会话元数据与绑定相符，但本次没有调用实时 thread-status RPC，不据此宣称完整单写停止域证明。

公开证据仅含原评论、原结果必要字段和哈希；不包含机器绝对路径、认证数据、原生 session/client/turn 标识、整个评论历史或环境。#15、S15、完整 Lite 和 Worker 运行准入均未由本次对账关闭。
