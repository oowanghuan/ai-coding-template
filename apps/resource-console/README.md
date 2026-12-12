# V4 本地资源池页面

2026-12-12 的 [OD-14 只读交付页](delivery.html)使用同一检出的十六份已核验文件。
保留 `delivery.html`、`delivery.css`、`delivery.js`、`delivery-preview.js`、`delivery-facts.js`、
`delivery-snapshot.js`、`delivery-current.js`、`delivery-impact.js`、`delivery-breakdown.js`、
`delivery-assignment.js`、`delivery-progress-records.js`、`delivery-progress.js`、`delivery-inspection.js`、
`management-model.js`、`management-proposal.js` 和 `management-reconcile.js` 的原路径。
使用隔离浏览器及已核验的文件包，旧托管服务已过期。数据摘要只检查固定内容，无法认证任意替换的脚本。
原工作包与[分版证据](../../docs/v4/evidence/od14-resume-20261212/requirement-events.json)
固定于 `b772ac53328d175486ff0c9da8f7bb6122fed9cd`。实际执行人、交期、投入、费用与 Owner 签认未知。

## 从交付计划直接看进度

1. 选「交付工作台行为」再点「前端交付与验收」。上方进展卡直接列出分派前核对的独立结果、未验收的原标准和下一位负责人。
   展开「追溯源码退回、修订、A/B 拆解与独立验证」。这份选摘截至 0cbaffe，依次展示退回、修订、影响走查、拆解和分派前核对。
2. 点「返回交付计划」，选「双供应商原生交付」下的「真实 Worker 首单」。核对本地通过的 24 项与实际未解除的阻塞。
   展开「核对本地验证范围与未解除的阻塞」查看原件。未连接 Ubuntu，未知操作不能重试。
3. 从工作包列表选择同一任务也能直接看进度。切换列表筛选仍保留选中项，返回时恢复原筛选与焦点。
   只有以上两项整理了这组进展。两版观察、后续报告和任务检查点见「查看计划观察时间和进展来源」。

[这两项进度的原件与完整版本](../../docs/v4/evidence/od14-resume-20261212/progress-sources.json)固定于
`0cbaffee41657d11dc6c53795b618d6e1550e511` 及其引用的以前版本。原计划保持原观察时间，超过建议预览期仍可看历史记录。
[独立走查](../../docs/v4/evidence/od14-resume-20261212/progress-review.json)核对页面与链接目标，未访问外链。

## 从进展核对原验收条件

1. 选「前端交付与验收」，点「核对原验收缺证的 3 项」。逐项查看原文、当时结论、后续修订能证明什么和仍缺的材料。
   展开所选条款的原件，核对原受审版本及历史报告。原五项整体未通过，未重新运行旧 16 项测试。
2. 在「独立检查 · A/B 拆解」查看 A 的版本差异清单、B 的复核意见摘要和非作者报告。
   这两项是走查样例。建议顺序通过了走查，真实 A 的验收和 B 的执行授权仍未知。
   三条 Advisor 回复分别对应原版拆解、分派前核对和历史进展。Owner 设计签认单列。
3. 选「返回进展」回到原入口，再返回交付计划。选「真实 Worker 首单」的「核对首单的 4 项原条件」。
   对照真实任务与独立 Gate、S12 用户路径、证据来源和依赖恢复。首单仍受阻，原操作结果未明时不得重试。

[条款与原始版本](../../docs/v4/evidence/od14-resume-20261212/criteria-sources.json) · [三次评审对应关系](../../docs/v4/evidence/od14-resume-20261212/criteria-advisor.json) · [独立走查](../../docs/v4/evidence/od14-resume-20261212/criteria-review.json)

## 另行查看需求版本和试填计划建议

1. 从「查看交付计划」进入「交付工作台行为」，打开「前端交付与验收」。核对「资源反查」与「原版演练」的差异。
   旧版说明 A 两次退回时 B 等待，新版比较单机离线和共享额度。没有真实接管。「另项 · 项目计划」对应同包的另一份成果。
   展开实施记录，可分别查看实现和受审版本、非作者记录、请审与回复。第八项原件保留旧版，当前模拟另从计划下方进入。
2. 选「预览计划建议」，区分新增需求、原验收缺陷和范围变更。可试填「让 Owner 找到旧版结论」、
   「Project Lead 核对，Reviewer 独立检查」和「从新版切回旧版，仅展示旧版的证据和结论」。
   选「对照原计划」，展开原安排和标准。修改输入或类型会清掉旧对照。取消、换任务或切换证据版本会清掉整份草案。
   不要输入敏感信息。没有提交、导出、分派或写回。标准能否实测由人判断。
3. 选「核对新版影响」。建议仍对应原计划，对照版是 `1b3c16e7b14dc74b137c45874defd31b97f9e5f0`，
   观察于 2026-12-12 21:26:59.073（新加坡时间）。先看建议影响和下一位核对人，再展开两版原件。
   「前端交付与验收」的证据引用从 29 条增至 30 条。切回原建议可以继续编辑，输入值和原版本保持不变。
   「真实 Worker 首单」的记录没有变化。两个相关缺口中只有「交付工作台行为」有更新。
   在「局部完成」下找「准备质量检查样例的准入材料」，可看到明确的前置和下游。
   [本版核对记录](../../docs/v4/evidence/od14-resume-20261212/impact-review.json)只适用于固定版本。
4. 在「前端交付与验收」的影响页选「试排两项交付」。先看业务目标和预期结果，填写受影响的用户，再点「继续拆解」。
   可以试填下面这组建议。两项都要列出交付物、角色、通过条件和复核证据。
   - A 由产品负责人整理版本差异清单。逐项对照两版账本，列明新增证据和保留的标准。交验两份原件与差异表。
   - B 由独立检查人整理复核摘要。按清单逐条打开原件，核对版本号与结论。保留逐项检查记录与截图。

   若 B 需要 A 的清单，选「B 等待 A 独立检查通过」。选「预览工作拆解」查看两项的共同依据。
   试用「修改拆解」看另一种安排，只有能分别交验并核实资源不冲突才适合并行。
   「撤销编辑」恢复上次预览。「取消拆解」清空两项并保留原建议和影响对照。
   返回原建议或改变上游输入会清空拆解。示例没有派单，实际人员、费用、交期及资源均未知。
5. 点 A 或 B 卡片内的「核对分派条件」。对照账本责任角色、建议角色和实际认领人，再看独立检查需要的条件与原件。
   两张卡都可以返回原位。「修改拆解」可把并行改成 B 等待 A。重新预览，检查 B 要求的 A 版本和独立结论。
   随后修改 B 的建议角色，点「撤销编辑」，应恢复上次预览的角色和顺序。
   回到「真实 Worker 首单」重做一份临时建议。即使没有直接前置，A 和 B 仍保留首单受阻。
   展开「核对任务、两版检查点与原始证据」，两版末条都指向原隔离验证。当前 Ubuntu 可达性、旧操作结果和实际认领仍未知。
   [双任务核对证据](../../docs/v4/evidence/od14-resume-20261212/assignment-sources.json)可直接对照两版账本。
6. 生成建议、拆解和核对分派时按原采集时间核对 24 小时期限，截止 2026-12-13 20:57:33.183（新加坡时间）。
   过期后仍可查历史与[原提案实测](../../docs/v4/evidence/od14-resume-20261212/preview-review.json)，无法再生成建议。
   已打开的对照不会在到期瞬间自动关闭。刷新页面不会延长期限。
7. 「返回交付计划」恢复入口。切到「双供应商原生交付」，核对「真实 Worker 首单」、两个验收缺口及 52 条原账本证据引用。
   共用缺口不增加工作依赖。「工作包明细」保留自己的列表筛选，可以通过中文标题或 ID 找到前置任务。

见[目标与计划走查](../../docs/v4/evidence/od14-resume-20261212/goal-plan-review.json)、[原任务导航](../../docs/v4/evidence/od14-resume-20261212/navigation-review.json)和[数据核对](../../docs/v4/evidence/od14-resume-20261212/facts-review.json)。
[团队协作走查](../../docs/v4/prototype/TEAM.md)和[早期原型](../../docs/v4/prototype/README.md)使用模拟数据，均不写本页数据。

2026-12-08 新增[项目交付总览](management.html)：自动加载随包冻结的真实 V4 公开台账，
展示目标、阶段、任务责任、验收缺口、原证据和下一步。可以按状态筛选、搜索并查看详情，
不需要手动导入数据。它是独立静态入口，不能把下面的合成资源/Store 视图当作 V4 项目状态。
准确版本的24项Node校验与8组真实Chromium旅程已有作者和独立执行结果，
见[页面截图、实际结果和边界](../../docs/v4/evidence/management-console-20261208/README.md)。
新增原任务提案入口：选任务、填写目标贡献/责任建议和可选验收补充、预览并下载待核对提案。
原任务、版本和标准保留；修改输入立即作废旧草稿。15项新增Node与10组受影响真实浏览器
已由作者及独立执行通过，见[提案结果与截图](../../docs/v4/evidence/management-proposal-20261208/README.md)。
新增「对照较新账本」：保留提案原版本，展示版本推进和关键冲突，并分开显示当前责任/原验收与建议。
来源缺失或过期时不能生成可登记结论；修改提案会清掉旧对账。准确版本18项Node与7条受影响浏览器
已由作者及独立执行通过，见[对账结果与截图](../../docs/v4/evidence/management-reconciliation-20261208/README.md)。
对照来源也是固定快照，不实时查询。预览/下载不等于登记、分派或验收；原台账写回与实际回执、完整管理闭环仍待完成，原运行网站未升级。

### 原台账登记接入：准备产物与实际回执分开

`framework/local/management_amendment.py` 是 Lead 侧的纯数据准备接口，未接入页面，也不是宿主写入器。
它只处理本项目原 `wp303-console-attention`：输入完整原账本字节、准确当前提交、同源原提案、
另行核对的选择及检查时间，输出精确 Markdown 修改、原任务前后值和写入前版本条件。
旧提案版本或全文哈希不匹配时拒绝；当前页面旧快照导出的提案不能直接套用到最新账本。
选择仅能追加明确选中的验收补充，并把目标贡献/责任文字记为建议；原授权、期限、预算、
任务状态、责任角色、原验收及其余任务保留。准备结果始终是 `prepared / not_written`，不是登记回执。

后续接入沿用原 Lead 工作树、原锁与 `publication-*.json` / `operation-*.json` 记录，不能让浏览器
携带凭据或直接执行写入。具体接缝是：

1. Lead 独立读取完整 Issue #3 与当前 Git 状态，核对选择引用的真实评审正文。`review_ref` 和哈希
   只定位材料，不证明批准；准备器明确返回 `external_review_verified=false`。
2. 在原单写者责任和原锁内，核对没有未决写操作，并再次比较 HEAD 与完整账本字节哈希。
   这两个相等条件是写入前条件，不是已实现跨进程原子 CAS。任一变化先对账，不能自动重基。
3. 未来准确审查过的写入接入才可使用准备字节；实际 commit 必须有原父提交和准确文件内容。
   发布继续用既有原记录：意图先持久化，推送/POST 的未知结果先按原身份对账，不能换标识重发。
4. 页面未来接收的**实际登记观察**至少绑定准备产物标记、原/新账本哈希、提案/选择哈希、评审引用、
   实际提交及父提交、远端分支读回、Issue #3 评论ID/正文哈希/读回。不存在实际操作时提交和评论必须为空。
   准备包中的 `readback_expectation` 给出静态绑定和待观察字段，不是实际回执校验器；
   完整读回责任仍在未来准确接入中，不生成或签认实际回执。
5. 只有外部可信接入保留真实读回后，页面才能显示“已登记到该版本”；这仍不代表人员认领、执行授权或工程验收。

本增量不启用上述宿主接入，也不把 `poll.py` 的已审评论投递器改成 PMO 写入服务。产品 Store 的
`intake/task_registration` 和质量签认的 `append-proposal` 不是本仓库工作包登记入口。实际写回、
回执接线和页面确认另保留待完成状态；不得由准备结果推断成功。

### 当前来源与登记回读：接入契约

新增 `framework/local/management_registration.py` 在同一修改准备器上承接两端输入，
不另设任务库，不替代原 Lead 的 Git/Issue 操作。它是无 I/O 的候选接口；具体测试和审查
状态以本轮证据及工作包最新记录为准，不能直接在带凭据的宿主 import 来试运行。

- **新提案来源**：可信采集方提供原提交对象、沿 `docs/v4/V4_WORK_PACKAGES.md` 的树对象和完整
  文件原字节。接口重算对象身份、路径和文件内容后，用该来源重新构造提案；没有“旧提案换新版号”入口。
  提案仍是待核对建议，采集时间必须保留，不能用页面打开时间刷新来源。现有 c301/a195 随包快照
  保持历史含义，不会因增加此接口就变成实时 HEAD。
- **实际登记材料**：只沿既有原 publication 记录采集 `push_intent` 和 `published_verified`
  原件、准确提交/父提交/树/账本原文、固定远端分支观察、原评论正文及 Issue #3 全分页回读。
  当前安装机制的 `body_sha256` 绑定正文，`readback_sha256` 绑定完整分页 JSON，两者不能混同。
  本轮代码交付报告不是用户提案的登记回执，不得借用它给提案标记成功。
- **一致性与真实性分开**：纯校验可以发现路径、对象、正文、原操作身份或提案/选择/评审引用的
  不一致；不能证明输入来自真实远端，也不能证明评审者身份、原锁占有或操作先后顺序。
  即使所有外供字节一致，仍不能仅凭这个返回值显示“已正式登记”。真正的登记显示必须由未来
  准确审查过的可信采集/发布接入保留独立读取依据，不能接受浏览器布尔值、上传的自称成功 JSON
  或未核验的哈希作为真实性证明。

| 用户阶段 | 本段应给出的可核对结果 | 仍需原可信接入完成 |
|---|---|---|
| 按当前来源重新草拟 | 新来源版本、原标准、新建议及来源观察时间 | 真实 HEAD/完整原文的独立采集；漂移后重新核对 |
| 准备登记 | 明确选择、前后原文、写前条件；尚未写入 | 原锁内核对未知操作及真实评审，再沿原记录执行 |
| 核对登记结果 | 准确提交、评论和原记录之间的一致/缺失/冲突结论 | 验证采集来源；不能把一致性视为远端认证 |
| 确认责任、检查交付 | 保留待确认状态和下一步 | 实际人员/Worker确认、独立产物检查及原结果回写 |

准确数据入口为 `create_current_proposal(base_capture, advice, now)` 与
`verify_registration(base_capture, proposal, reviewed_selection, prepared_at, capture, now, *, expected_publication_identity)`。
前者没有旧提案参数；后者重算原修改准备，不能把外供的“准备成功”对象直接作为正确结果。
原 publication 文件名只用作准确身份，不作为可访问路径。`read_count` 保持发布前读取数量的
原含义，回读数量另列，不能修改历史字段来满足新检查器。

原评审正文与回读中的原评审行必须一致，所选改动的绑定不包含该评论自己的 ID，
避免自引用；登记材料再同时绑定完整选择和原评审正文。标记和哈希仍只证明字节关系，
不会自行证明作者身份、独立性或批准权限。正常一致结果仍保留 `registered=false`、
`assigned=false`、`accepted=false`；页面必须显示“原登记观察内部一致（来源尚未认证）”，
不能截取其中一个提交链接就换成“任务已分派”或“交付通过”。

遇到未完成推送、评论结果未知、过期或冲突，保留原记录并显示待对账，不换操作标识重试，
不续期、不重新授权。当前没有启用新的网页上传回执入口、宿主写者或网络采集器；此契约也不
改变原 HTTP 服务的代次、数据卷和结束时间。

静态入口为 [index.html](index.html)。`file://` 用于只读快照；完整操作入口由项目方搭建并提供本地 HTTP 地址，用户无需自行接线。

2026-12-07 当前状态：原连接桥16项、原生浏览器登记5项、有限授权3项已有各自准确范围的作者与独立验证。新增 Linux 固定合成执行链 `7b290531` 已由作者和非作者各通过42项检查，覆盖原Store执行/导出及故障保全；[运行证据](../../docs/v4/evidence/linux-console-execution-20261207/README.md)。完整应用入口 `a0de05e` 的11项应用检查与两条真实浏览器旅程已由作者和非作者分别通过：[实际运行证据](../../docs/v4/evidence/assembled-console-20261207/README.md)。已验证固定文档任务登记、有限授权、执行、导出查看与重启保留；固定合成本地试用已在 `127.0.0.1:18743` 启动，私密能力入口已交付Owner；七项实际访问/同CID同卷重启观察通过，原15分钟批准不续期，服务约3500秒后停止。[本次服务证据](../../docs/v4/evidence/local-console-hosting-20261207/README.md)。同项目资源投影 `bdf8f55` 仍为SOURCE GO/NOT_RUN，当前网站未升级该功能。真实Codex Worker、Linux质量取证/Gate及完整Alpha仍未通过，不能用固定合成任务替代。

以下带“source only / NOT_RUN”的章节保留各次增量当时的范围；最新状态以本段、工作包§0及§16后续记录为准。原M5/B1失败保持，不影响另行准确审查过的有限隔离容器验证结论。

- 初始为空；点击「查看演示」浏览明确标记的合成场景，包含多个工具、模型供应商与共享额度组。
- 点击「导入项目快照」，选择既有项目 `.ai-org/state.json` 或受信控制器的 `Store.inspect()` JSON 输出（不超过 2 MiB）。
- 按状态、Worker、工具、供应商、机器或能力筛选；查看工作包的独立里程碑、证据引用和检查点。
- 「需关注 / 执行前核对」汇总项目暂停、预算、一致性问题数量，并定位资源异常记录、任务阻塞与检查点未决操作；按钮只打开原详情。
- 重新导入才会更新。原始状态文件没有观测时间时显示未知；导入时间不会冒充观测时间。
- 清除或关闭页面结束查看；不写浏览器存储、不上传文件、不修改项目状态，不显示认证身份或凭证引用。

这是 WP-303 的**只读快照前端**，不是在线管理服务或完整 Alpha。它直接投影既有
`local-state/1` 与 `worker-runtime/1`，不新建任务权威源。展示校验只检查可读取的
结构，不替代完整 Schema、权限、Gate 或签认核验。未知状态不推测为可用；共享
额度组成员分别展示，额度状态不换算成虚构的剩余 Token 或恢复时间。

available 只表示快照记录状态；即使记录为可用，认证/授权未记录有效或额度组受限
仍会单独提示核对。原“资源状态需关注”计数保持按 Worker 状态计算，不是所有问题
数量。缺失、错误形状和协议中的 unknown 不会被视为未暂停、零阻塞或零未决操作。
空数组仅表示无记录，不证明无阻塞或可以派单。本页不按时间判断授权有效，不计算
可执行集合，不执行检查点的 next_actions。

当前协议 blocking_conditions 是字符串数组；字符串以文本显示，非协议对象保留
条目数量并标记需核对，不展开未知键。unknown_operations 是对象数组，只显示数量
及信息是否完整，不展示操作载荷。consistency_errors 也只投影数量/形状，不展开可能
含被拒绝敏感值的诊断。每个任务最多展示前 20 项阻塞，新关注区最多展示前 50 个
来源，均显示总数与截断提示；原任务和恢复入口仍可查看对应详情。

新增「首个文档任务」源码入口：预览 → 确认登记 → 使用已有有限批准。默认未连接，
所有操作禁用；快照、演示和清除快照都不建立或撤销操作项目绑定。静态 HTML 的
CSP 仍禁止网络；新增本机服务/认证桥/bootstrap 源码尚未激活，本轮不可端到端运行。

`task-flow.js` 的 `bindTrustedAdapter(send)` 只供以后独立审查过的可信 bootstrap
绑定一次固定回调，不是认证措施。后端 `framework/lite/console_flow.py` 复用
`plan_document_task` 和 Store 原有登记/授权动作，保持 Store 为唯一任务权威。
浏览器只提交目标、控制器允许的文档选择、正负验收条件；确认仅提交 opaque handle
和 true，不提交 actor、宿主路径、命令、批准、签名或审查 pins。控制器负责固定
合成项目身份/范围、验证原有限批准，且须先独立准入自己的运输、认证和执行边界。

控制器必须沿既有持久证据机制保全完整原输入和 attempted 记录，并同步返回 True；
失败不得写 Store。恢复须排除其他实例/进程写者、读取最新完整 bundle，不能用旧
pre-attempt 输入或 fresh=True 伪装恢复。ConsoleFlow 的 RLock 仅保护单实例；
下述新增 bootstrap 补合作进程锁与原输入磁盘实现，仍不建立 PMO 数据库或实际部署。原 operation ID、原 payload、CAS 和
回执都绑定保留；缺少原输入、尝试后没有回执、冲突或一致性问题时保持阻塞。

写入前可编辑并重新预览，旧 handle 随之失效。编辑后必须重新预览才可登记；已有
写意图后不能重草拟。客户端任何变更请求失败后粘性只读，即使后续看到回执也不
自行恢复可写；只核对原操作，等待可信控制器恢复。预览响应丢失可用 describe 找回
已保全 handle，不能创建新请求代替。页面关闭不是撤销写入，持久恢复由可信控制器
负责。授权记录/到期时间均为 Store 观察，不推算当前有效，也不启动 Worker。

尚缺：独立准入的执行域与准确启动器、下述桥的运行验证、实际前后端联通、
执行/独立验收/中断恢复用户旅程。这里没有把登记、导出或按钮点击算成 Store 验收。

`demo.js` 仅是展示形状的 UI 夹具，不宣称通过完整项目协议校验，也不是当前机器
的状态。两家真实 CLI、自然额度恢复、完整接管仍按各自工程证据验收。

候选测试须等准确执行边界重新独立准入后才能运行，旧 A01 标志不能替代准入。`tests/console/test_console.py` 在沙盒内调用
沙盒内编译的固定 QuickJS，验证实际 JS 投影与交互；轻量 DOM 夹具不等同于真实浏览器
布局验收。精确命令、退出码、输入指纹及浏览器验证状态见本次交付证据。

本轮新增 11 个后端测试方法、16 个客户端/表单检查，以及 Advisor 7404884423 要求的
4 类完整阻塞详情检查，全部 prepared/not_run。JS 回调夹具不证明真实 Store 运输或浏览器布局；
后端 fixture 单独复用真实 Store，二者仍待端到端连接验证。

Advisor 7407503201 后续源码修订：验收对象的 positive/negative 字段键序不影响等价性；
分别逐项比较两个数组，仍拒绝判据内容、长度、数组顺序或正负归属变化。补充预览、
状态复读两个键序正例及两组变更反例，客户端检查源由 16 增至 20，仍全部 not_run。
当前执行域/可信连接缺口不变，详情修复仅在 Advisor 明确范围内获得源码 GO。

## 本机连接桥源码（尚未激活）

- `ConsoleBootstrap` 接收可信调用方固定的项目、actor、文档范围及项目树外已有私有
  artifact 目录；持有整个生命周期的非阻塞 flock，锁 inode 不删除。原输入保存为
  逐版本证据链，文件和目录 fsync 后才允许 Store 写入；恢复严格核对最新 head、
  所有版本、绑定及回执，缺序列/未知尾部/失败保全阻塞，不用 fresh 重置。
- 该锁仅约束同机、同 artifact 目录的合作控制器，不隔离恶意同身份进程、其他目录、
  绕过 bootstrap 的 Store 写者、原生 Worker 或另一台机器。调用方必须保持唯一受信
  controller，并在整个服务期间持有 bootstrap。fork/关闭后不能继续使用实例。
- `ConsoleTransport` 只做请求分派；固定 IPv4 loopback origin、精确 Host/Origin、
  256-bit 随机 capability 的 Bearer 头、无 CORS。仅固定静态资产和五个原动作，严格
  JSON/重复键/头/长度校验；没有浏览器提供 root/actor/批准/命令/签名 pins 的入口。
- `console_server.open_console_server` 是供以后准确受审启动器调用的显式绑定 API，
  不是已部署服务或可直接启动的 CLI。仅绑定 127.0.0.1 的指定非特权端口，单线程，
  请求行2KiB、头总16KiB/64行、正文128KiB，读取总期限5秒（不声称控制器处理也有
  5秒硬中断）。拒绝重复头、TE/CL歧义、Content-Encoding、Expect和Upgrade并关闭连接。
  不记录请求/令牌；只有可能已交控制器的变更响应丢失才锁定写入，不因取消静态GET封锁任务。
- `console_resources` 只从可信保护的准确资产集合预读字节；服务版 index 的 meta CSP
  与 HTTP CSP 同为 connect-src self，并增加 `local-bridge.js`，原静态文件保持 none。
  此方法不是源代码哈希准入工具；启动器仍须保证资产与代码版本受审且不被候选改写。
- capability 由可信启动器每次随机生成，只通过本机入口的 `#v4-cap=...` fragment
  交给浏览器，不放 query、页面资产、日志或持久存储。客户端先清除 fragment，再绑定
  一次固定回调；没有合法入口就不发请求。请求不带cookie、不跟随重定向、不重试。
  响应流限制512KiB；失去变更响应后，原客户端保留原句柄并只读核对。

新增15个bootstrap、16个transport、10个server测试方法及9个client bridge检查均已
准备，全部 **not_run**。server测试源包含实际合成Store→HTTP→登记→关闭→恢复旅程，
但没有执行；callback/HTTP测试源不等于真实浏览器。QuickJS的ASCII解码夹具不证明
浏览器Unicode解码行为。旧测试不重复计入本轮通过数。

当前没有运行URL或已启动服务。恢复运行必须先取得准确环境/启动器独立准入；旧M5
A01和一次B失败结论保持，不因源码已写而开放宿主执行、额外容器或供应商调用。
# Read-only quality records (source only)

The fixed controller now accepts `quality-status` with only the original flow
handle. `ConsoleBootstrap.provide_quality_observation` is a trusted-only ingress
for immutable artifact bytes, original delivery requests and the exact Store
authority digest; it is never an HTTP route. With no supplied artifacts, the
registered task displays missing stages. Restart does not silently restore an
in-memory quality observation. Changed authority bytes require a fresh trusted
observation. Original registration/CAS inputs remain in their existing history.

The projection reuses export/capsule/quality-plan/collector/Gate record formats,
checks their links and observes the fixed Store before and after reading. It
does not run the collector or Gate, verify signatures, or accept a task. A
recorded `passed` is labelled as a report not independently verified, with
unknown collector/source observations retained. Quality read failure does not
clear a previous mutation's unknown outcome. The observation is cooperative,
not proof against hostile rollback or arbitrary external writers.

Prepared checks: 13 projection methods, 4 real fixture/bootstrap/HTTP-dispatch
methods, and 8 client/DOM cases; all **not_run** on the unadmitted M5. Dispatch
tests do not start a socket, and DOM fixtures do not prove browser layout. No
service or candidate execution is enabled by this source change.

## Fixed synthetic execution bridge (source only)

The trusted bootstrap may inject one fixed fixture with
`configure_fixture_execution(worker_id, session_id, actor, path, content, invoke, ...)`.
There is no default invocation callback and no browser configuration route.
Supplying a callable establishes a dependency, **not environment admission**:
the entire candidate and each operation must still run inside an independently
reviewed boundary. The original M5 profile and B1 failure remain unresolved.
`execute_fixture_operation` is a future fixed dispatcher, not an admission
checker, CLI launcher or generic shell executor.

The page sends only `execution-status {handle}` or
`execute-fixture {handle, confirm:true}`. The controller preserves each original
claim/prepare/run/submit/release/export request, actor, CAS revision and attempt
in the existing immutable input chain before invocation. Store remains the task
authority; callback return values are not evidence. A start/run receipt must be
backed by the corresponding actual workspace phase. An attempted operation
without a verified durable observation stays blocked, including after restart;
the controller does not replay it under a new ID.

Legacy flow records remain readable. Once execution is configured, a v2 envelope
wraps the unchanged flow and its execution provenance in the same directory and
lock. A restored controller does not reconstruct the invocation dependency.
The public status excludes worker/session/actor identities, paths, content and credentials; an
export is explicitly synthetic and unaccepted. Exported terminal status cannot
enable another execution request. Lost responses retain the original handle
and keep browser writes locked even after read-only reconciliation.

An observed original export can feed the existing read-only quality projection
when no explicit trusted quality observation was supplied. This uses the actual
captured bytes and original delivery requests. An unknown export is not shown as
missing. Capsule/plan/collector/Gate stages remain absent until independently
provided; the bridge does not invent an oracle, signature or Store acceptance.

Prepared execution integration, transport and client cases remain **not_run**.
No current service, browser or worker is enabled. The first usable startup still
requires a concrete reviewed launcher and actual execution-domain admission.

## Browser-generated first handshake (source revision)

The page response and the real fetch both use `same-origin` referrer policy.
For this non-CORS POST, `no-referrer` would serialize Origin as `null`; the
same-origin policy preserves the expected Origin on the same-origin request
([Fetch Standard](https://fetch.spec.whatwg.org/#append-a-request-origin-header)).
Exact Origin/Host and capability checks remain unchanged. The client removes
the capability fragment before its first request; it never forges an Origin
header or enables CORS.

`tests/console/browser_handshake_cases.py` prepares three real-browser cases:
the native first describe succeeds, native no-referrer/null Origin is refused,
and a foreign-origin native request is refused. These cases require a separately
admitted browser/server harness and are **NOT_RUN**; they do not start services.
Mock-fetch/hand-authored HTTP-header cases do not prove a browser handshake.

## Trusted fixed-fixture startup composition (source only)

`framework.lite.console_fixture_launcher.open_fixture_console` is the trusted
product composition over the existing assets, bootstrap and loopback server.
Its root, project/actor binding, original-input directory, fixed fixture and
port come from a reviewed trusted caller, never an HTTP request or CLI string.
It uses an already installed synthetic Store and existing worker/session records;
it does not create a second authority, provider account or model session.

An explicit serving-boundary lifetime dependency is required before startup.
Providing a context manager is a dependency contract, **not proof of admission**;
the complete candidate, imported modules, assets, Store and original-input
directory must actually be inside the separately reviewed execution boundary.
The present M5/B1 failure is not waived. The implementation has no self-admitting
environment flag, default host fallback, automatic browser opening or new job.
Execution is disabled unless the trusted caller separately supplies and binds
the reviewed fixed invocation dependency.

The startup context holds the bootstrap lock until the server has closed. Its
session exposes a one-use fragment URL to the trusted caller; do not print it,
put it in a query, persist it, or include it in public evidence. The session can
serve bounded requests and stop accepting further requests. This lifecycle is
not evidence that an already launched worker or every external writer stopped.
Exiting does not reset the Store, delete original provenance or retry an unknown
operation. Reopening uses the original binding/history, with no automatic
authorization or execution rearm.

The intended user journey has separate trusted steps. The browser drafts and
registers the fixed document task. The trusted caller reads the original request
and supplies an independently approved finite authorization through
`provide_authorization`; it does not infer approval from a click. The browser
then confirms that existing authorization. Only after that does the trusted
caller explicitly enable the already bound fixed fixture; the browser may
request execution and read its original export. Capsule, oracle, collector,
Gate and independent acceptance remain separate existing quality mechanisms.
The trusted session forwards `capture_delivery` and `provide_quality_observation`
to those existing interfaces: original requests, protected artifact bytes, caller
pins and exact authority digest are retained. It creates no pins, grant or
signature, and does not run quality tools. Quality observations remain in memory;
reopening requires the trusted caller to supply them again after reconciliation.

`tests/console/browser_fixture_journey.py` prepares those three native-browser
stages using actual served scripts, normal DOM input/clicks and native fetch.
The original first-handshake helper is reused. No helper creates a grant, starts
a service/browser or supplies output content/acceptance pins through the page.
The future admitted harness owns the actual server loop, page/context/browser,
cleanup and independent Store/receipt observations. These stages and the new
launcher tests are **NOT_RUN**; there is still no admitted runtime or usable URL.

Platform scope, reconciled with Advisor 7433446111: the fixed execution dispatcher
calls the current `framework.local.runner.run`, which requires Darwin and
`/usr/bin/sandbox-exec`. A Linux B2 network diagnostic cannot run or admit that
path. Browser/HTTP-only validation may be prepared separately for a suitable
reviewed POSIX environment, but no such current boundary has been admitted.
That narrower validation would not establish the runner, export or full journey.
The present M5 outer-boundary failure remains blocking even though macOS has
the required executable. No Linux backend, remote bridge or platform fallback
is introduced by the startup composition or this clarification.
