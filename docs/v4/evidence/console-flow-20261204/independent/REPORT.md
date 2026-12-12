# 独立源码评审：首个文档任务入口

复核者：`/root/independent_issue15`，未编写本轮产品实现或产品测试。最终准确对象为 **`3c3bf1019063dc10e196c778510d29259f0981e4`**，基线 `e1f868265f835b14fecd966b0097b330fb5b7eea`。11 个变更文件及 11 个既有依赖共 22 个 Git 输入已逐 blob/内容哈希绑定，见 `SOURCE_INPUTS.json`。最终追加提交仅把客户端测试夹具的授权状态 `active` 改成真实 Store 使用的 `granted`。

**限定结论：SOURCE-only GO。功能验收仍 BLOCKED，执行环境未准入。** 此结论仅覆盖有限草拟、原 Store 登记、使用既有有限批准的编排与表单/回调适配源码，以及 Advisor 要求的阻塞详情修复。不是完整前端、已部署控制器、实际端到端旅程、S15、native 或 Lite 产品验收。

## 已核信任与行为契约

- 可信 bootstrap 固定 root、project、actor、文档范围和 bootstrap identity；浏览器仅能走 describe/draft/register/authorize/status 白名单，提交任务三字段或原 handle 与严格 True。没有通用 getattr/RPC、shell、浏览器提供 actor/root/decision/expiry/host refs/签名 pins 的路由。
- 原批准只能经可信控制器专用方法输入，绑定完整原 draft、registration operation、WP 哈希和修订；该方法不是浏览器动作。引用和哈希本身不证明 Owner 批准，验证来源、范围与预算是可信调用方责任；页面点击不会制造批准。
- 后端复用既有 intake 和 Store 的登记/授权事务，不修改其权限、CAS 或 operation 语义。原 payload、ID、expected revision 及完整回执 action/actor/intent/result/revision 一起核对，恢复路径同样核对。缺批准、不一致、旧 CAS、过期等由原 Store 再验证；前端阶段不是当前执行准入。
- 写尝试先加入 attempted 并经同步 preserve 明确返回 True 后，才允许 Store.change。错误保留尝试事实；恢复后尝试存在而原回执缺失则禁止重发。已提交回执只能读取，不能用重启、刷新、换 ID 或重新草拟掩盖未知结果。
- 保存的 bundle 是原请求/尝试证据，不是第二套任务或审批权威。Store 仍是任务权威。控制器必须保全最新完整版本，并阻止 fresh 覆盖既有证据；模块不提供该磁盘实现。
- RLock 只串行化单实例。可信 bootstrap 必须隔离其他实例/进程写者，确认旧写者停止，恢复最新原 bundle。传旧 pre-attempt bundle 或 fresh=True 不构成恢复，也不由本模块证明安全。
- 页面默认无回调绑定、表单禁用、没有网络 transport/server/bootstrap。导入快照/演示不建立操作权限，清除快照不撤销已发请求。绑定函数仅接受以后独立审查的固定回调，本身不是身份认证。
- 编辑会使已展示草稿失去可登记状态，预览重新绑定新 handle；发起写后内容不再重草拟。所有变更请求失败后客户端粘性只读；只读核对可以更新观察，不能清除该未知状态。失败读取也使缓存写阶段失效。
- 丢失初次或替换预览响应时，通过 describe 找回控制器已保全 handle，不再发 draft。非 draft 回包要求原任务定义、handle、registration ID、已有 authorization ID 保持，回执及 revision 不倒退；冲突不成为可用新状态。
- 显示采用明确字段投影和 textContent；不显示任意后端异常、批准载荷或宿主路径。执行相关标志表示“本入口不支持执行”，不会硬编码断言当前没有其他 Worker 在运行。

## 审查中处理的具体问题

| 发现 | 最终源码处理 |
|---|---|
| R1：未知写只存在内存，重新构造可能重新允许同一请求 | attempted 持久保全早于 Store 写，恢复缺回执阻断；严格 preserve True |
| R2：状态接口固定 worker_started=false，可能与后来实际任务状态矛盾 | 改成 worker_execution_supported=false 的入口能力标志 |
| L1：实例锁与真实恢复边界混淆 | 明确单实例锁、可信 bootstrap 的唯一写者和最新 bundle 责任，禁止 fresh/旧版本伪恢复 |
| R4：读取失败后缓存可写阶段仍启用 | readVerified 失效即禁写；成功读取不解除变更结果未知 |
| R5：渲染回调失败后错误断言“未发送写入” | notify 捕获异常并锁定未知；初始显示失败不发送，发送后失败不作零发送断言 |
| R6：同 handle 回包可变更任务定义，表单却保留旧内容 | 对原定义、原操作身份及单调回执/修订作一致性检查 |
| Advisor 7404884423：详情同时出现“阻塞未知”和“无记录” | 仅非空 blockers 才附加列表文本；缺失/错类型/空数组/非空数组分别准备完整 dd 精确比较 |

上轮对 `c179288` 的独立静态审查确实漏掉了最后一项组合详情矛盾；本轮接受 Advisor 更正，不改写历史报告或沿用旧结论忽略 REVISE。四类最终表达分别为仅“阻塞记录：未知”、仅“阻塞记录：未知”、“阻塞记录：无记录（不证明无阻塞）”和真实条目文本。新增测试源检查完整字段，不只是查找“未知”子串。

这些都是源码控制流审查及修订，不能写成已执行反例变绿。早期工作稿未全部记录初始哈希，`REVIEW_TRACE.json` 明确其工作稿属性；最终 GO 仅绑定上列准确 Git SHA。

## 实际做过与没有做过

实际仅执行标准库文件读取、Git 对象读取/哈希、Python AST 构造，以及 HTMLParser 对唯一 ID、本地脚本、无内联脚本、connect-src none、标签目标和初始禁用控件的结构核对。Lead 的 11 源输入清单与本复核从 Git 读取的哈希一致。

准备的 11 个后端测试方法、16 个客户端/表单检查及 4 个新增完整详情场景，**全部 not_run**。没有导入任何候选模块、运行 Python 行为测试、执行 JS 或 JS 解析器、启动浏览器/server/container/native/model/provider。JS 仅人工模型静态阅读；没有真实浏览器、人工专家或端到端模拟运行的声明。后端真实 Store fixture 与前端 callback/mockDOM fixture 仍是分离测试源，不能宣称已联通。

剩余交付条件包括：独立准入的执行域、准确可信 bootstrap/持久保存/认证 transport 与跨实例写者隔离、原事务及异常路径实际运行、浏览器行为、首任务执行、独立验收和中断恢复。当前 M5 A01 与 B1 失败保持；本次源码结论不能解除这些阻塞。

## 自然触发的有限观察

只读核对了 Lead 保全的 07:25 原 run 和 ACK 字节哈希，并核对选取台账与 `e1f868` 的 Git 哈希。该自然轮次在 pending=0 时选择此 source task，记录 queued、thread busy/no start，随后模型 ACK；这是任务驱动选择与实际队列送达的观察，不是 idle 启动或完整无人干预交付。后续 Advisor 输入单独处理。169 对 168 评论正文比较来自 Lead 保全结果，本复核没有重新向 GitHub 拉取，不冒充独立远端再验证。

`manifest.json` 给出公开副本和私有原件哈希。证据仅包含有限报告/输入清单/审查轨迹，不重复提交私有运行配置或整个源码树。
