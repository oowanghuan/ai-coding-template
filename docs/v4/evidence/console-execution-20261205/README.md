# 固定合成执行接线与首次浏览器握手：源码交付

准确源码：`394151f6bbad9c8a33e3df4ec4696b4b35d73540`，基线 `4df4794`。
复用原 Store、runner、delivery 以及 ConsoleBootstrap 输入历史，没有第二任务库。
作者为 root/native_readiness/wp302_recovery；非作者 independent_issue15 的
[准确 SOURCE GO](independent/REPORT.md)仅适用于本提交。行为、浏览器、部署均 **NOT_RUN**。

## 已实现的范围

- 可信入口固定 fixture 的 worker/session/actor、路径、内容和调用依赖；浏览器只传原 handle
  与有限确认。callback 存在不是环境准入，也不会从配置、布尔值或恢复数据重建 callback。
- claim → prepare → run → submit → release → export 每步先持久化原 operation、CAS、
  attempted/observed，再调用既有组件；读取实际 Store 回执与 workspace 阶段，不采信返回值。
- 未观察到的副作用保持 unknown，恢复不换 ID 重试。run 回执须匹配原 operation_id；
  v2 执行历史之后即使追加哈希自洽的 v1 尾记录也拒绝降级，原历史与证据保留。
- 导出仅显示合成成果未验收，并可通过已有质量投影读取真实捕获字节/原交付引用；
  不生成 oracle、capsule、签名、collector/Gate 成功或 Store accepted。
- 有限 UI 状态区分未配置、待执行、步骤进展、导出与阻塞；丢失响应保持原 handle 与写锁，
  只读查询不清除未知。导出终态不能再启用执行。

非作者 EXEC-UI-R1 指出终态 can_execute 投影须拒绝；EXEC-R2 要求实际 run.operation_id
绑定原操作；两项与历史 v2 降级保护均已在准确源码修订，未冒充行为关闭。

## Advisor 7426111019：首次握手整改

页面响应头与 fetch 改为 same-origin referrer policy。依据
[Fetch Standard 的 Origin 追加算法](https://fetch.spec.whatwg.org/#append-a-request-origin-header)，
原 non-CORS POST 的 no-referrer 策略会把 Origin 序列化为 null；新策略保留同源 Origin。
精确 Origin/Host/Bearer 门禁不变，fragment 仍在首次请求前清除；没有伪造 Origin 或开放 CORS。
真实浏览器首次 describe、原 no-referrer/null 拒绝、异源拒绝三个 helper 已准备；它们需要
单独准入的实际 browser/server harness。当前没有真实 200/403、布局或可用 URL 观察。

## 验证与缺口

21 个集成方法（15 个非 runner、6 个实际 runner 路径）、4 个 dispatcher 方法、8 个
JS/DOM 检查、3 个真实浏览器 helper 均 prepared/not_run。另有一个调用 JS 检查的 wrapper，
不重复算成功数。仅标准库 AST、文件哈希与 Git 差异检查，未导入候选。
输入绑定见 [source-check.json](source-check.json) 和独立报告；旧测试数不累加成通过数。

M5 原 A01 与已用 B1 失败保留；B2 单次诊断仍待批准，成功也不自动准入产品。
现有 server 还是库入口，完整可信固定 fixture 启动组合与真实浏览器 harness 尚缺。
后继仅准备源码组合，运行须待准确环境和 launcher 独立准入；完整页面、两 CLI、恢复、
独立 Gate 与 Lite/S15 均未验收。

## 自然脉冲与公开进度缺口

原事件 `v4-continue:3f81b5ad131b72f7f4d113feb1b4644f7cf87324a41ab4ba8742e210d523b197`
于 2026-12-04 22:25:15 UTC 创建，22:25:35 实际模型 ACK；原记录为 queued，未记 start_intent/
turn_id，不能证明原生 idle 启动。独立限定观察见 independent 中的自然脉冲记录。
后续 Advisor 三条评审及 7429391163 介入单独保留，不宣称此次为无干预连续交付。

7429391163 指出公开任务长期仍 ready。核对后确认本地有实际实现和检查点，但提交与公开
回执滞后，原 12:00 UTC+7 检查点也已错过；这是 Lead 的公开状态同步缺口，不能归咎于
源码授权不足或 B2。完整 184 条 #3 评论已与此前 180 条逐字核对，新增四条全部处理；
当前源码推进不需要新 Owner 裁定。18:00 完整可操作前端仍有实质延期风险。
