# 2026-11-29 本地 PMO 重启恢复

这是 Owner 手动恢复指令触发的真实运维案例，执行者为当前 Project Lead。
不是全自动 Session 恢复、独立工程验收、原生 Worker 接管或自然额度恢复证明。
权威仍为工作包账本和 Issue #3；原始私有证据保存在原 Broker 目录的
`reboot-recovery-20261129/`，没有建立第二套状态系统。

## 恢复基线和实际保留

- OS 启动：2026-11-29T08:43:00Z。中断前最后有效检查点：06:42:20 UTC，
  PR #13 `f3a940898e44f13a6181d8ebd66434826f32b35c`，已处理 Advisor7251919671，
  结果7252011693。两项前端修复已关闭。
- 唯一 worktree / 分支：`v4/coordination-design`，初始 Git 干净、无 stash。
  11 个有 upstream 的本地分支均 0 ahead / 0 behind。PR #4–13 全部 open Draft；
  PR #12 `c2c8a4ad991bd4ead616cf033284ad15d9373634`，main 保持
  `8ed245f5a5c7adeebd31b3f31272164ee85a1d39`。未合入、未发布。
- Issue #3 读取全部分页，共 93 条，是当时数量而非读取上限；没有遗漏待处理
  Advisor。原生 PR 讨论/评审记录为空，具体范围以 Issue 中逐 SHA 评审为准。
- Broker 配置、22 个历史通知及 ACK、7 个续做事件及 ACK、6 个发布操作、
  29 个前台发布记录可对账；没有发现未确认发布或待处理旧通知。
  历史 transport journal 的 queued 不能覆盖实际 ACK，二者分别保留。
- 三个本地交付 ZIP 哈希匹配。两个旧 `/tmp` 取证引用已失效，原引用留档；
  现存持久原始证据仍在，公开 Store-binding 清单 16 文件全部匹配。
  不据此保证所有临时字节都能恢复。

## 轮询、绑定与实测

原 LaunchAgent 在重启后已注册并加载，唯一标签
`com.ai-coding-template.v4.project-lead`，RunAtLoad 及每小时 10/25/40/55 分均未改。
首次重启后执行 08:48:09–08:49:27 UTC。25 次早期执行在 continuation 子步骤
记录 `[Errno 2] No such file or directory`，外层仍 waiting / exit 0；具体缺失对象
未从该错误定位，不能把退出码 0 当模型投递恢复。后来子步骤明确报告预算到期。

旧绑定 Session 的 native 状态为 notLoaded；当前 Session 为 active、cwd 匹配。
Owner 指令授权恢复后，在原 poll.lock 下备份并更新现有绑定，再读回核对。
没有创建或唤醒另一个 Session，没有改变模型或权限。锁竞争实测返回
`single_instance_busy`。这是当前上下文接管证据，不是远端全部写者停止证明。

由于没有新 Advisor 意见，采用独立命名的两个**恢复验证**事件，未伪造评审或
重放旧评论。临时探针接入原轮询和原通知桥，使用同一原子锁、journal、ACK。
范围仅人工一次、原定时一次；显式短期截止；不调用供应商、不增加续做激活。
执行日志与最终状态见 [recovery-observations.json](recovery-observations.json)。

人工 run `20261129T151742911343Z` 于 15:18:01 UTC 实际 ACK 并保存处理结果。
自然 run `20261129T152519368753Z` 于 15:25:19 开始、15:25:54 完成；
原 LaunchAgent 投递的消息于 15:26:04 实际 ACK，随后对账并持久保存处理结果。
二者 client ID、消息指纹和绑定身份均与 journal 匹配。15:26:28 关闭探针，
生产 poll.py / session_delivery.py 恢复原字节；当前绑定保留，continuation 配置
和代码逐字节未改。所有探针及原历史记录保留，不重复触发验证。

探针部署前作者隔离验证：原通知桥 16 项加 3 项恢复反例，共 19 项通过；
Broker 38 项通过。反例覆盖命名/ACK/去重、unknown 不重发、触发来源/绑定/
期限拒绝。第一次系统 Python 经 xcode-select 遇沙盒拒绝，原失败保留；改用
实际 framework Python 路径、保持相同隔离后通过。测试使用替身 transport，
不能替代后续实际链路。探针源码/测试/失败与成功输出持久保存；不标独立评审。

## 授权和 Worker 对账

OD-09 的 WP-301/302/303 开发范围仍有效。有限自动续做累计 7/8 次，截止
2026-11-29T08:00:00Z 已过，算术剩余 1、有效剩余 **0**；配置和历史计数不变。
Ready Set 的 factory/checkpoint/control 三项均 done，不能重置 ready 来消费预算。

当前 Project Lead active；旧 Lead notLoaded。未发现本项目旧产品 Worker 进程，
现有 Codex TUI/daemon 是当前管理会话。其他项目进程未接管、未终止。
此仓库没有生产 `.ai-org/state.json`、Worker Registry 或活动 Assignment/Lease；
它们在测试夹具里的对象不代表实际在线资源。台账未登记已部署远端 Worker，
未探测未知远端，不以本机重启推断远端进程停止。

## 已推进的 P0 准备与交付门槛

本轮读取 CLI version/help，没有模型调用：Codex 已从历史 0.169.0 变为
0.172.0；Claude 为 2.1.332。元数据及 launcher 哈希见
[native-preflight.json](native-preflight.json)。launcher 哈希不冒充完整二进制或
配置封存；旧认证记录也不代表当前准入，历史 Claude 最小环境误报已解决，
不能把它重报为 Owner 未登录。新的版本差异使受信启动边界需要重新精确核对。

首个可运行多供应商版本按以下实际门槛交付，不先扩展展示页面：

1. **WP-301 接入**：固定当前两种 CLI 的入口、有效配置/工具、认证和最小权限；
   无凭据隔离反例验证后独立评审精确 launcher。满足既有 A01 才执行已授权
   首任务，绑定 Store 权限与真实 receipt。第三个合成 Adapter 保留扩展验证。
2. **WP-302 恢复**：注入受限状态 → 整组停接单 → 保存未提交内容 → 原写者安全
   停止/隔离 → 合格 Worker 接管 → 一次有效交付；再验证队列重启恢复。
   unknown 外部结果先对账。注入恢复与真实配额恢复分别记录，不耗尽配额。
3. **WP-303 可用闭环**：确定性调度器独立于 PMO 模型在线；首任务至独立 Gate；
   再把现有只读 console 接到授权 Store 和真实操作回执。当前页面仍非在线管理台。
4. **第二台机器**：复用 Worker 注册、quota_group、显式主 Store 与接入协议；
   先确定权威/租约时钟、认证、断网 fencing、交付回执和撤销规则。OD-02 现为
   Issue 主账本单写者提案，尚未裁定；远端接入/部署权限及目标环境也是实际阻塞。
   不用共享 JSON 文件或更改页面状态冒充跨机执行权。

当前没有尚未执行的原有限 Ready 项；普通 OD-09 整改不需要重复批准。
独立执行证据、完整 writer stop、原生两供应商真实任务、恢复一次交付及 Alpha
仍待完成。新自动激活要有效新预算/期限；新的跨机部署或费用需对应裁定。
没有绕过受信入口的交付日期承诺。

## 下一次如何减少人工恢复

本次人工输入用于重建模型上下文和明确接管权；Broker 原先只知道已消失的
Session，不能安全猜测新的写者。launchd 自动恢复只覆盖读取，并未自动重建
模型上下文。新增仓库根 `AGENTS.md` 指向原系统、完整 §16 和恢复检查；
修复旧临时证据指针，并校正两条已关闭评审的验收状态。

后续在既有恢复工作包内，需要受信的新 Session 注册/旧写者 fencing、
持久证据完整性检查、将 IPC/ACK/处理与进程退出码分开呈现，以及先检查已到期
预算再尝试 IPC 的健康诊断。此处列为差距，不声称这些自动能力已实现。
