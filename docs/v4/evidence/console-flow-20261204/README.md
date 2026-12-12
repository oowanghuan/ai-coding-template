# 首任务表单与原 Store 编排：仅源码交付

受审源码：`3c3bf1019063dc10e196c778510d29259f0981e4`，基线
`e1f868265f835b14fecd966b0097b330fb5b7eea`。本轮有限项为
`wp303-frontend-flow-source`。后端作者为既有 native_readiness，上层表单作者为
Project Lead；非作者 independent_issue15 对准确 Git 对象给 SOURCE-only GO。
完整前端、Lite、S15 与运行准入均未因此通过。

## 交付内容

- `framework/lite/console_flow.py` 仅有 describe/draft/register/authorize/status 五种浏览器动作。
  固定合成项目、Owner actor、文档范围、bootstrap 与持久保全回调由可信控制器提供。
  草拟复用 intake，登记和有限批准复用原 Store。页面不能传入宿主路径、actor、命令、
  原批准、验收签名或 pins，批准只能由可信控制器核验来源后单独提供。
- 原请求与 attempted 事实须先同步持久保全；固定 operation/CAS/payload 不重建。
  写入结果未知时保留原句柄，恢复缺回执时阻断重试；回执需核对原 action、actor、
  intent、完整 result 及准确 revision。登记前可重预览使旧句柄失效，尝试后不可替换。
- `task-flow.js` 与表单仅定义固定回调适配，默认不连接。独立显示可信项目，快照/演示
  不决定操作范围。编辑使旧预览不可登记，待处理请求阻断双击；读取失败使旧可写
  观察失效。任何变更请求/显示更新出现未知后粘性只读，仅核对原操作。
- 同句柄的任务内容与原操作引用不能改变；读取不回退修订或已提交回执。
  记录的授权状态/到期时间不推算当前有效，执行准入始终 not_checked。
- Advisor 7404884423 指出的详情矛盾已采纳：缺失/错类型阻塞不再追加“无记录”；
  空数组保留“不证明无阻塞”，非空才追加明细。历史 c179 静态 GO 报告保留，
  不能覆盖此次 Advisor REVISE。新版本请求准确源码复核，功能仍 BLOCK。

## 验证与证据

[source-check.json](source-check.json) 绑定 11 个变更文件。实际只进行了 stdlib Python
AST、HTML ID/本地资源结构与 Git whitespace 检查，没有 import 候选模块。
新增 11 个后端测试方法、16 个 JS 客户端/表单检查、4 类完整阻塞详情回归均
**prepared/not_run**。attention 总检查源由 12 改为 16；原 25 项夹具需随新导航
调整，未计为新增验证。JS 解析器、产品 JS/Python、浏览器、服务器、容器执行均为零。
JS callback 夹具与后端真实 Store fixture 分别存在，不声称已端到端连接。

独立静态审查见 [REPORT.md](independent/REPORT.md) 与
[review.json](independent/review.json)。早期 R1 持久尝试事实、R2 能力/观察区分、
R4 失败读取禁写、R5 错误后的发送事实、R6 原任务定义不变等修订仅在源码层关闭。

## 实际通知与授权边界

[pulse-observation.json](pulse-observation.json) 保留原 07:25 自然计划任务观察：
完整读取 168 评论、pending=0，从 e1f868 的任务状态选择唯一 ready；入队结果为
thread busy after add/no start。07:25:55 实际模型 ACK 与完成分开记录。
后续 Advisor 7404884423 进入模型后另于 08:32:46 ACK；完整 169 评论中前 168 正文
未变。该意见在本轮前台合并处理，不把 Advisor 介入后的源码交付称作完全无新评论
或无人干预的连续交付，也不增加 S15 验收次数。原私有 journal、ACK、binding 保留。

## 尚未交付的运行能力

没有 HTTP/IPC 服务、认证桥、固定 live bootstrap 或跨进程 writer fencing 实现。
RLock 只序列化一个实例；可信 bootstrap 仍需证明唯一写者、保全最新原 bundle，
不得拿旧 pre-attempt bundle/fresh=True 绕过恢复。保全回调契约不是实际持久系统已验收。
CSP 仍 connect-src none，页面未打开、服务未启动，不存在可提供给 Owner 的运行地址。

当前 M5 A01 合成环境标记反例、已用完且失败的 B 探针及其清理记录原样保留；
没有追加容器、供应商、新会话、权限改变、费用、main 合入或发布。
目标仍为 **2026-12-05 18:00 UTC+7** 本地合成完整流程，**同日 12:00** 检查风险；
尚缺独立准入执行域、可信连接与执行/质量/恢复联通，存在实质延期风险。
源码有限项完成不能缩减这个目标或冒充可操作交付。
