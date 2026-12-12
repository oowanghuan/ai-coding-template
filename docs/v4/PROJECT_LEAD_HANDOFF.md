# V4 Project Lead 跨机器交接

**2026-12-12 已恢复。** 先查[工作包 §0 和 §16 后续增量](V4_WORK_PACKAGES.md)、
[本机恢复记录](evidence/od14-resume-20261212/README.md)和 [Issue #3](https://github.com/oowanghuan/ai-coding-template/issues/3)。
Owner 已解除重启暂停。新会话在确认旧线程卸载后于原锁内接管，原轮询、通知、OD-10 续做已启用。
17:25 新加坡时间自然投递并实际收到新意见，17:40 再次读取且无重复投递。再次中断须重新核对原生身份和在途操作。
原网站已过期。当前可查看[只读交付页](../../apps/resource-console/delivery.html)与[独立的模拟流程](prototype/README.md)。
旧 attention16 未运行，#15 目标对账修订仅离线验证。勿用后面的历史暂停状态覆盖新记录。

**历史入口：2026-12-09 [同会话重启交接与完整前端重构要求](PROJECT_LEAD_HANDOFF_20261209.md)。**
Owner要求当前工作收尾、完整前端功能/UI重构并重启后resume。原轮询已卸载，
续做和通知开关暂时关闭；历史绑定/授权/预算保留。本页以下为旧日期快照，
不要用其“最新”字样覆盖上述接续文档和后来的Issue/工作包事件。

快照日期：2026-12-02。Owner 要求将当前工作汇总入仓，交给另一台机器继续。
本文件是接手导航和交接快照；任务权威仍为 [工作包账本](V4_WORK_PACKAGES.md)，
授权/评审事件权威仍为 [Issue #3](https://github.com/oowanghuan/ai-coding-template/issues/3)。
接手时必须再读最新状态，不能用本文覆盖后来发生的事件。

**最新：2026-12-03 16:54 UTC，M5 已正式接管，后文旧机记录作为历史保留。**
Owner 已明确要求全面接管并启用原轮询、完成 #15 的目标型持续推进整改（OD-10）。
Mac mini 原 V4 LaunchAgent 于16:39 UTC卸载并持久禁用，旧通知绑定关闭；最终头
`515d2a7d926fb4487878bb82c740ee28577b3913`，仓库干净。停写后完整迁移16,919文件、
1,802,034,973字节，逐文件大小/SHA-256一致；原32组通知/ACK、7组续做/ACK均匹配。
M5过期副本另行归档，原日志/授权未重置。新机原会话身份、正确V4分支目录、loaded
状态及空队列已经实测，原 :10/:25/:40/:55 调度已加载，16:55首自然周期成功。
[正式接管回执](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7385680250)
记录单写、完整清单指纹、旧机最终/新机HEAD和授权变化。原生产脚本保持，#15候选
隔离验证及准确版本独立评审另行进行；自然轮询成功不代表无人干预研发验收。

**2026-12-03本机恢复增量（后续事件优先于下列历史段）：** Owner已明确授权Mac mini
恢复V4原通知服务与当前已加载Session唤醒。原label于01:50:35新加坡恢复，保留
:10/:25/:40/:55；01:55首自然周期读124条成功但无新事件，不算通知闭环。当前绑定
为实际本机Session，旧绑定/原1012及后续共1092份记录保全，35旧ACK未改。
自动研发仍disabled、过期有效0；新2小时/1次验证预算及候选两文件部署均待Owner
明确批准。准确状态/证据见工作包§16.32和
[恢复记录](evidence/notification-restore-20261203/README.md)。不得复用本文静默改绑。

两项WP-302待审已分别取得限定静态GO：f9e3490→7353445695，09ae145→7353447980；
前台回执7353686243，无通知ACK。新broker建议通知/保全候选完整受审
`306aeed98c5fc0deb34fa6206162965db816e051`（实现11ba560），请求7353894486，
作者/非作者A01各95通过，非作者另8探针通过；生产尚未部署，原6940b176结论不扩用。
普通文档/后续产品HEAD不得自动替换这个请求的对象。

WP-301已只读确认本机Docker可达，见工作包§16.33和
[准确准入检查](NATIVE_LAUNCHER_ADMISSION_20261203.md)。精确镜像/无凭证探针已准备，
尚未下载/执行或准入真实CLI。WP-303首任务入口并行推进，完整Lite仍未交付。
以下“轮询保持停用/待审”均为当时历史状态，以原账本和最新Issue校正。

新节点准备与工作接手使用[接入规程](NODE_ONBOARDING.md)及两份模板。
本仓Codex配置已停用继承的supabase服务，CLI解析已核实；当前旧会话工具目录
仍可见，重载生效待验，不调用该工具。全局配置未改，原broker不需整包重同步。
复盘建议实施及准确限制见工作包§16.28。
Advisor7342893085已对d9db2ba给规程/模板/配置限定静态GO；现有会话重载、
N01–N06和真实接入工程证据仍待完成，不把静态复核当整机或Alpha验收。

**2026-12-03最新增量：** 未启动恢复的慢文件核验移出共享权限锁，严格保留与启动
竞争的revision/完整指纹比较。实现`f18bac478a641b79eecfb87122a0c31dee03c243`，
最终68中65通过、3跳过，独立请审；见工作包§16.31与
[证据](evidence/prepared-lock-20261203/README.md)。不自动关闭下面f9e3490的复核请求，
不恢复已停用的后台轮询/预算。

**2026-12-03前项：** Advisor7350762138对a2c6695给出“原保全回执未核对”REVISE。
已在A01复现并修复为`6e21843d5838e0515cd845dc4b08a54cd455f34b`，专项7+相关回归36
全部通过；新SHA复核待回。普通检查点不能替换原保全，合法新保全及历史重读保留。
见工作包§16.30与[证据](evidence/preservation-receipt-20261203/README.md)。不扩成真实
停机证明或Alpha验收，不续自动预算、不写通知ACK。下段为上轮历史交付。

**上一产品增量：** WP-302受信恢复事务实现
`b5a28b8f1fab59a1b34c18f2869e6cf9c8a4cbd3`，最终365项中362通过、3跳过。
通过合成观察/A01固定进程接通保全unknown→最终检查点→更高fence→一次逻辑交付，
未实现或部署真实全部写者停止观察器；有外部副作用/额外unknown仍拒绝。独立复核
待回，具体边界和失败轮次见工作包§16.29与
[证据](evidence/provider-reconciliation-20261202/README.md)。普通开发不因等待本轮
复核整体停工，自动轮询/预算保持旧停用状态。

**上一轮产品增量：** WP-302 claim/dispatch/restore的慢文件工作并发修复，
实现`36ee99a1d715ff8237ce4dce8b184a3cfadbe0a9`，专项16通过，回归及准确输入见工作包§16.27与
[证据](evidence/handoff-file-work-20261202/README.md)。这是新的产品评审对象，
Advisor7339912076已给32752eb三慢路径限定静态GO，非作者执行待补；
下方6940b176的GO仍只覆盖原broker修复。

**新机更新：2026-12-02 02:52 UTC已登记仅前台写责任。** 新会话核对旧机停用结果、
最新远端及106条Issue评论，在原broker锁内备份历史配置/checkpoint并登记实际身份；
旧通知绑定和自动续做均关闭，未新建调度器。1012份既有journal/ACK/运行及脚本记录
逐文件指纹保持，私有证据仍在原broker持久目录。此次接管不恢复自动预算，不是产品
跨机验收；具体范围及可见记录完整性的限制见工作包§16.26。
Advisor7333056798已对6940b176的前置缩进修复给出限定静态GO；前台接收无通知ACK，
非作者实跑和候选部署仍待完成。下方旧快照按其当时日期保留。

**停用更新：Owner已明确取消旧机轮询并要求本会话停止工作。** 2026-12-02
02:26:03 UTC（新加坡10:26）已核验旧V4 LaunchAgent卸载且持久disabled，没有相关
poll/continuation/notification进程；旧通知绑定enabled=false，续做enabled=false、
owner_paused=true。历史绑定备份、journal和ACK保留，预算次数/截止未改变。
本次最后写入仅补齐停用交接记录，不再继续研发或处理新评审；旧机未经Owner明确恢复
不得重新启用。新机器尚未由旧机会话启动或验证，其实际接收身份和接管记录仍需新方核对。
私有停用凭据位于原broker的 `owner-stop-latest.json` 和对应 `owner-stop-*` 备份目录。
下文的原始交接快照保留；其中“旧调度尚未停用”的历史状态由本段更新取代。

## 1. 先定位正确代码

| 项目 | 本次核实值 |
|---|---|
| 仓库 | `https://github.com/oowanghuan/ai-coding-template.git` |
| 工作分支 | `v4/coordination-design` |
| 当前交付载体 | [Draft PR #13](https://github.com/oowanghuan/ai-coding-template/pull/13)，未合入 |
| PR base | `v4/worker-onboarding`，`c2c8a4ad991bd4ead616cf033284ad15d9373634` |
| 本交接文档之前的完整交付/受审SHA | `6940b176d2b6a1ad701c59870f59149263b94242` |
| 最新代码实现SHA | `92b9744f27079e9d212b92d3e01bb62aa18836b4` |
| main | `8ed245f5a5c7adeebd31b3f31272164ee85a1d39`，不是当前V4工作成果 |
| 文档生成前本地 | 一个worktree、无stash、工作区干净、没有未知外部写入 |

新机器在目标目录不存在时可先只读取得分支：

```sh
git clone --branch v4/coordination-design https://github.com/oowanghuan/ai-coding-template.git ai-coding-template-V4
cd ai-coding-template-V4
git status --short
git log -5 --oneline
```

已有目录先检查Git状态，不覆盖、不reset/clean。本文件的提交会比上述受审SHA更新；
它是交接文档增量，不把代码评审对象偷偷换成新的文档HEAD。核对最新远端、PR和Issue。
禁止运行V3的新项目初始化流程、删除Git历史或创建第二个项目状态源。

## 2. 产品目标与交付清单

产品是 **Multi-provider, Model-agnostic Engineering Resource Pool**：组织现有Coding
Agent资源，统一任务、授权、Worker、共享额度、执行证据、独立验收和恢复；不重造
模型执行引擎，不把Claude/Codex两家写死进核心。第三个合成Adapter应无需改核心即可接入。

最近目标为本地Lite Alpha，当前仍未达到。完成顺序与验收产物如下：

| 顺序 | 必须交付 | 当前缺口 |
|---|---|---|
| 1 | 单个真实Worker在Store授权下领任务，产出真实成果、receipt并进入Gate | 精确原生launcher边界尚未准入；fixture不是实际供应商执行 |
| 2 | 第二真实供应商并行，保留N-provider协议 | 依赖首条真实执行链及另一供应商独立准入 |
| 3 | 额度组限制、停工、检查点保全、故障接管、一次逻辑交付 | 全部写者停止、unknown对账及restore/claim等恢复工作仍有缺口 |
| 4 | 空/已有项目接入、首任务、准确状态和Lite完整用户路径 | 需要端到端及非作者工程验收；当前页面主要是快照/DOM夹具证据 |
| 5 | 自然额度事件、新机/跨机工作与Team | 分别取证；不能用同机模拟或本次人工交接替代产品跨机验收 |

先读 [纲领](V4_CHARTER.md)、[Owner决策](OWNER_DECISIONS.md)、工作包§0与**§16全部增量**，
再用 [架构](V4_ARCHITECTURE.md)和[验收计划](V4_ACCEPTANCE_PLAN.md)确定边界。
历史§16.1–15包含调用/资源池/恢复/前端基础，§16.16–23包含最近恢复和运维修订。

## 3. 最近完成的工作，及不能扩大解释的结论

| 工作 | 准确版本/证据 | 当前结论 |
|---|---|---|
| 普通checkpoint采集并发修复 | 受审 `ce3b02d048f3b3313f4e6e42f027e137e8ada9fd`；工作包§16.17–18 | Advisor7259067856限定源码GO；非作者执行未补齐 |
| 停机确认慢核验误停同池Worker | 实现 `de14c8628b0fb69648c90a07b49da3153538a615`；受审 `dfe6bebc15e333ebc72c90472e2e815c5203a52b`；[证据](evidence/stopped-validation/README.md) | Advisor7301900867限定源码GO；新增9+不重叠回归84=93作者测试；不证明全写者停止或完整恢复 |
| broker初始恢复修订 | 实现 `ac7f8d24cf1d5515caef56d87566b9eeb472996a`；[证据](evidence/broker-recovery-20261201/README.md) | 严格角色解析、漏选审计、GET有限退避、预算/绑定保护；仓内候选，未部署 |
| 新请审普通引用不能关闭旧意见 | 实现 `a4737caff2801c9d5a048eda019f385bb5617be4`；[证据](evidence/broker-receipts-20261202/README.md) | 两种请求前缀需准确事件标记，唯一历史合并回执固定双方原文指纹 |
| 引用/围栏中的完整标记不能关闭事件 | 实现 `c2df78f73a44a6ca58addecaaede04b86ebd2eae`；输入版本 `8ecb047f2a38c3cead0dfa55303d0ce02a93ff66`；[证据](evidence/broker-marker-positions-20261202/README.md) | Advisor7331944492关闭角色后引用/围栏问题；前置缩进另列REVISE |
| 前置缩进不能被lstrip提升为控制标记 | 实现 `92b9744f27079e9d212b92d3e01bb62aa18836b4`；受审 `6940b176d2b6a1ad701c59870f59149263b94242`；[最新证据](evidence/broker-prefix-indent-20261202/README.md) | 作者87方法、另38旧断言、104条历史回放通过；9输入绑定。新SHA独立复核待回 |

不同轮次测试数不能相加。作者实跑、Advisor独立静态复核、非作者实跑、生产部署和
完整产品验收分别记录。当前broker候选最终实现同时使用共享前缀解析、协议位置标记、
历史元数据白名单与固定历史回执；不要用某个中间版本替换最终代码。

最新已处理事件：[7331944492](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7331944492)，
其对象为 `2ff240ff387ce8e4f423f983a99ee670750dcf0a`。
最新复核请求：[7332052628](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7332052628)，
其对象为 `6940b176d2b6a1ad701c59870f59149263b94242`。
本轮全量读取105条评论，没有该请求之后的新回复；接手时重新取全部分页。
这条旧事件已ACK、整改、公开回执并精确读回，不要再次处理或重放它。

## 4. 下一位Project Lead的工作顺序

1. **先完成接管核对。** 读取最新Issue所有页、PR heads、Git所有worktree/stash、旧机
   checkpoint和操作记录，确认唯一写者。没有新机器接管记录之前只读核对。
2. **处理最新broker复核。** 若仍无新意见，记等待独立复核，不再向旧意见索要重复GO；
   若有REVISE，在原范围用反例修正。即使GO也不等于候选已部署；提升仓外固定副本前
   核查准确受审版本、原部署授权、隔离验证、备份/回退和单实例边界。
3. **回到产品关键路径。** 推进WP-301准确launcher/无凭证边界材料；WP-302继续审计
   restore/claim文件工作锁、全部写者停止及unknown恢复。普通OD-09开发已获授权，
   不需要每项重复批准，也不要仅停留在展示层或无限重复已关闭broker测试。
4. **依证据开展真实集成。** 只有准确执行边界独立通过后才做真实Worker；再接第二
   供应商和完整Lite流程。非作者工程证据缺失时如实保留，不由作者代签。

原生路线见 [NATIVE_EXECUTION_OPTIONS.md](NATIVE_EXECUTION_OPTIONS.md)：专用本机Linux
执行域与现有CLI只产文本/独立执行器两案均未准入。12月1日旧机观察为Codex0.172.0、
Claude2.1.333、Docker28.1.1客户端存在但daemon不可达；这是历史观察，不能代表新机。
新机重新核对版本/有效配置/工具面；不因硬件更新、登录成功、safe-mode或禁shell认定A01成立。
文档里的12月2–6日为Asia/Almaty条件目标，不是自动日程或保证交付日期；接手时更新实际依赖。

## 5. 代码与测试入口导航

| 用途 | 路径 |
|---|---|
| 当前运维候选/协议说明 | `tools/project_lead/{poll,continuation,session_delivery}.py`、`tools/project_lead/README.md` |
| broker测试 | `tests/project_lead/`；最新改动为 `test_receipt_positions.py` |
| Store/Worker生命周期 | `framework/local/store.py`、`framework/local/lifecycle.py` |
| 检查点、停机确认、接管 | `framework/local/handoff.py`、`framework/recovery/` |
| 供应商调用、工厂、Store绑定、运行控制 | `framework/adapters/{invocation,factory,store_binding,control,preservation}.py` |
| 停机并发反例 | `tests/adapters/test_stopped_checkpoint_concurrency.py` |
| 本地观察页 | `apps/resource-console/`；不能把其快照证明当成实时生产控制 |

**不要直接在带GitHub/供应商凭证的宿主运行候选pytest/unittest、import候选模块或
仓内broker。** 当前证据的外壳在仓外运行标准库编排，冻结候选输入，只在无网络/
无凭证隔离域内执行候选。公开 `harness.py.txt` 是证据副本，不是新机已获准入的启动器。
其Python/macOS路径可能依赖旧机；先验证新机路径/政策/标记探针，不通过就保留阻塞，
不能为了通过测试关闭保护。保存原始命令/退出码/统计/输入指纹，绑定准确提交。

## 6. 旧机私有材料：仓库里没有，不能凭空重建

从旧机 `~/Library/LaunchAgents/com.ai-coding-template.v4.project-lead.plist` 的
WorkingDirectory发现既有broker，本机为 `~/.codex/v4-project-lead/`。以下属于私有机器
记录，不入Git、不贴Issue；若实际迁移该运行角色，须先检查内容后以私有方式交接：

| 材料 | 作用/处理 |
|---|---|
| `ongoing-work-checkpoint.json` | 最新写者、下一工作、已处理事件与交付回执；沿用既有记录，不造替代PMO状态 |
| `session-binding.json` | 旧线程/cwd/socket证据；归档保留，不能原样作为新机有效绑定 |
| `continuation-config.json`及续期记录 | 范围、次数、截止独立核对；搬机不充值 |
| `notifications/`、`continuations/`及ACK | 接受/实际接收/去重历史；逐字节保全，不把queued改成ACK |
| `operation-*.json`、`publication-*.json`、`runs/`、待发outbox（若有） | 未知外部动作及已发回执对账；同一未知动作不能换ID重发 |
| 已部署固定脚本及配置、LaunchAgent定义 | 作为停用归档和精确版本来源；不可盲目激活或复制全局认证 |
| `broker-recovery-20261201/`、`broker-receipts-20261202/`、`broker-marker-positions-20261202/`、`broker-prefix-indent-20261202/`、相关`wp302-evidence/` | 原始证据；仓内有脱敏副本，保留原件位置和指纹 |

本次快照：28个通知与28个ACK、7个续做记录与7个ACK；未知发布0。数量仅用于起始核对，
搬运前须在停止旧写者后重新取最终清单。不要把整个 `~/.codex`、`~/.claude`、认证缓存
或Keychain当成迁移包；新机通过合法官方入口独立登录，不能复制token冒充接入。

旧生产文件指纹如下；它们与仓内候选不同，不能混淆：

| 文件 | SHA-256 |
|---|---|
| poll.py | `1a864763d010c9452caab186d653e276ab1797e8d417f30140afac32b8a5e514` |
| continuation.py | `cbceee49b729f89730de517e69df3211e6bf559eb5dd5bf77ef6a7521caaebc8` |
| session_delivery.py | `6b272a3663488ec38085406ceae88162f0642847f54309314c896665fea329b2` |
| test_restricted.py | `c665671fc0b82ce328414a5f1e349d279fd439d8f708990002c237785bfa3ad4` |

## 7. 实际切换清单：先停止旧写入，再启用新写入

- [ ] Owner明确接收机器/会话和切换范围；该记录不由本文代填。
- [ ] 停止旧V4调度继续派入，核查旧会话及相关进程；确认停止/卸载/可靠隔离旧写者，
  不按名字pkill、不终止其他项目。跨机文件锁不提供唯一写者保证。
- [ ] 取得最终Git与私有记录快照，记录未提交/未推送成果、未知操作及待处理意见。
  发布结果未知先查远端，不盲目重试；确认没有两台机并发回复/改同一分支。
- [ ] 新机验证材料完整性与最新远端状态，保留旧绑定、journal和ACK原字节；缺少私有
  运行状态时可以读源码/讨论方案，不能声称恢复旧broker或凭空置零历史。
- [ ] 核验新会话真实身份、cwd和loaded状态，记录明确的交接/绑定变更与回退步骤。
  新会话不继承旧thread ID、socket或激活计数；不能复制旧绑定后直接启动。
- [ ] 只按原权限和准确审查版本启用一个有效调度入口；不顺手部署未审候选。
- [ ] 实际新事件分别记录传输接受、模型收到ACK、处理及公开回执；后继去重另验。
  不重放已关闭意见制造“通过”。回退先停新写者，再核对是否恢复旧方。

自动续做仍累计**7/8**，截止 **2026-11-29T08:00:00Z**，有效剩余**0**；机器Ready
三项均done。§16.19曾提议仅使用原剩余1次、截止2026-12-02T13:00Z，目前**未生效**。
换机器、换会话、新批次ID、技术GO、Owner普通“继续”均不自动续期。普通OD-09实施
授权与定时自动激活预算不同；真实供应商另受独立审查的精确launcher边界约束。

## 8. 可直接交给新机器会话的起始指令

> 接手现有AI Coding Template V4，不初始化新项目。先读根AGENTS.md、
> docs/v4/PROJECT_LEAD_HANDOFF.md及其要求的权威文档，使用v4/coordination-design。
> 先只读核对Git、PR #13和Issue #3全部分页，列明本机与旧机交接状态、当前最新评审、
> 剩余授权和预算。只有确认旧写者停止/隔离且本机接管记录有效后才承担写责任。
> 保留既有私有checkpoint/journal/ACK，不复制认证或旧线程绑定、不新建PMO状态库。
> 当前待审代码基线6940b176d2b6a1ad701c59870f59149263b94242，后续交接文档提交不自动
> 改变评审对象。先核对该版本最新意见，再推进已授权OD-09产品关键路径。候选执行
> 保持A01隔离，不在带凭证宿主直接运行；不续自动预算、不调用未准入的真实供应商、
> 不合main、不发布、不新增费用。收到真正的新通知才ACK，处理结果准确回写原账本。
