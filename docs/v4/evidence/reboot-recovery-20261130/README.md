# 2026-11-30 Owner 触发的再次重启恢复

这是现有本机 Project Lead 通知接入的人工恢复，不是自动会话重建、产品 Worker
接管或完整 Alpha。原始私有记录保存在原 Broker 的 `reboot-recovery-20261130/`。

## 核验与恢复

- OS 启动时间为07:41:22 UTC。原 LaunchAgent 已注册，仍每小时10/25/40/55分
  运行；重启前后的日志有 TLS 握手及连接错误，最近失败不能归为单一会话原因。
- 恢复基线为 `ce3b02d048f3b3313f4e6e42f027e137e8ada9fd`。唯一 worktree、
  Git 干净、无 stash；PR #4–13 均 open Draft，远端准确 HEAD 与本地分支一致。
  main 保持原版本。全部96条评论通过连接器及原 Broker GitHub CLI分别补读。
- 六个 broker 发布操作均有发布记录；42个 publication 文件含历史操作及读回副本，
  未发现未确认发布。原24个通知及7个续做事件都有对应ACK。旧记录逐字节备份，
  不是把 transport 的 queued 状态改写成 received。
- 原生接口核验旧绑定 notLoaded、末轮 completed；当前会话 active、cwd匹配。
  当前本地进程已核查，另一个 Claude 进程属于其他项目，没有接管或终止它。
  原 poll.lock 内保存旧绑定及历史字节后更新现有绑定，再读回核验。
- 原通知桥手工投递此前未处理的真实评审7259067856；实际模型输入收到后，
  08:41:23.934398 UTC ACK。使用原事件ID、指纹及client ID，没有合成新评审。
  私有 `manual-real-review-delivery.json` 与原 notifications journal/ACK分别保留
  transport接受和模型收到两项观察。
- 前台运行原 poll.py：`20261130T084138828763Z`，08:41:44 UTC完成全部读取，
  comments_read=96、pending=0，continuation明确因到期blocked。进程退出0。
  此次是人工执行，继承环境的trigger字段为`0`，不解释为自然launchd运行。
  本轮未复验自然定时端到端投递。

## 漏选原因与评审处置

请审7258407522正文以HTML幂等标记开头，角色前缀在第二行。原pending分类要求
正文从角色前缀开始，因此没有识别该请审及其关联的Advisor7259067856。
这解释了为何pending=0不能证明已处理全部意见。本轮通过完整前台补读处置；
根AGENTS.md增加前缀格式及恢复核对要求。生产poll.py、通知桥和续做模块不变，
前置标记的通用解析兼容尚未实现；旧事件与评论不改写。

[Advisor限定GO](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7259067856)
绑定恢复基线，关闭普通检查点采集长时间持锁问题。源码与作者84项记录复核不是
非作者执行或完整工程验收。工作包§16.17–18及S06-Manual-Checkpoint同步范围。

## 保留边界

原自动激活7/8，截止2026-11-29T08:00:00Z已过，有效剩余0；配置和全部历史ACK
未改，未充值或创建新ready项。OD-09普通实现范围仍有效。CLI只读版本仍为
Codex0.172.0、Claude2.1.332；没有重新验证认证、执行供应商任务或扩大A01准入。
代码没有丢失，但本次恢复不能保证未来新会话自动继承责任。完整writer-stop、
其他恢复路径锁等待、真实供应商执行与一次交付、自然额度恢复、Alpha仍待验。
