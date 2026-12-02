# Mac mini 通知恢复：部署事实与新候选分开记录

Owner在当前V4原生会话明确授权恢复本机通知轮询及已有Session唤醒；另行审批自动
研发预算。这里只操作本仓库对应原有broker，不涉及Agent Runtime。任务仍以
工作账本§16.32为准，Issue #3为事件台账，本目录只是证据。

## 实际恢复

- 原机2026-12-02 02:26:03Z停机记录：V4 LaunchAgent卸载、持久禁用、匹配进程0、
  绑定和continuation关闭。引用已保全的原件，不冒充新一次远程主机观察。
- 2026-12-02 17:45:28Z只读native核对：当前已有线程/工作目录匹配，active，队列0。
  当前写责任与实际线程相同。新绑定使用本机socket，不恢复旧绑定的线程ID或路径。
- 原1012份与后续共1092份记录逐文件快照保全，包含旧绑定、journal、通知/续做ACK。
  原认证未复制。正常旧broker会刷新活动operation的reconciled_at；原字节在恢复前
  副本中保留，不声称所有活动路径在轮询后哈希不变。
- 本机缺少websockets。私有安装15.0.1、CPython3.9/macOS arm64轮子，官方PyPI
  元数据与轮子SHA256均核对：
  `a625e06551975f4b7ea7102bc43895b90742746797e2e14b70ed61c43a90f09b`。
  固定PYTHONPATH仅用于V4原label，没有全局Python安装或候选代码导入。
- 2026-12-02 **17:50:35Z**，原label `com.ai-coding-template.v4.project-lead`
  enable/bootstrap退出0；launchd显示四个calendarinterval与runs=0。
  保留本地每小时 **:10/:25/:40/:55**（Asia/Singapore）；RunAtLoad=false，无kickstart，
  第一计划轮询为12月3日01:55。云端建议后7分钟，即:17/:32/:47/:02，待Advisor确认。
- 运行三文件哈希仍为tools/project_lead/README.md列出的历史部署版，候选未替换。
  当前通知绑定已启用；自动续做仍disabled/owner_paused，旧期限已过、有效剩余0。
  7个历史activation与7个真实ACK保留，累计上限8未改。新预算仅提出，未生效。

私有原始证据在既有broker的`notification-restore-20261203/`：激活前清单、native
只读结果、绑定/配置备份、依赖来源、launchctl原始输出和独立运行目录。公开报告
[7353717051](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7353717051)，
新运维意见请求[7353721765](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7353721765)。
两连续无人干预日历周期、空闲Session实际唤醒、模型ACK/处理/回执仍待逐项观测。
不使用前台读取或手工发送替代，不把模拟断网/重启写成整机实测。

01:55:05.156新加坡首个[自然周期](first-natural-cycle.json)真实开始，01:55:09.465
结束success，读取124条、pending0、continuation disabled，没有通知或POST。
这是调度触发/读取证据，不计为“收到新意见并处理”的完整验收周期。下一次02:10。
同周期后1092份恢复前副本逐字节不变，35份历史ACK在活动目录也未改变。

随后02:10:04.896–02:10:09.008的[第二自然周期](second-natural-cycle.json)读取125条，
pending0、continuation disabled，无投递/ACK/POST。连续两个日历触发已证，**新意见
闭环仍0个**，空闲Session自动唤醒未证；不得把两个空轮询算成Owner要求的完整验收。
此刻下一计划02:25；云端具体调度及新运维意见仍待Advisor回执。

Owner十项验收此时的真实状态：

| 要求 | 已有证据 | 尚缺 |
|---|---|---|
| 固定调度自然触发 | 01:55/02:10两次calendar运行，未kickstart | 后续持续运行观察 |
| 发现新Advisor有效意见 | 已读全历史并前台闭合4条新意见；当前两轮无新Advisor输入 | 恢复后真正新事件的自然发现 |
| 投递到正确Session | 当前原生只读身份/cwd/队列核对、绑定更新已完成 | 新事件的实际native投递 |
| 无人工唤醒并处理 | 历史生产有旧机证据，本机尚无 | 本机空闲Session自然唤醒/处理 |
| 模型实际ACK | 35份旧ACK原字节保持，没有新ACK | 模型实际收到本机新通知后写ACK |
| 自动GitHub反馈 | 当前报告/请求由已激活前台发布并读回 | 自然唤醒后的无人工反馈 |
| 去重 | 两空周期没有重开已前台处理意见；候选独立fake探针通过 | 本机新事件处理后的真实后继去重 |
| 断网/重启/旧写者恢复 | 隔离fake网络/重复/unknown覆盖；旧机持久禁用原件 | 本机真实故障和客户端重载；未做影响其他项目的整机试验 |
| 到期停止研发、通知继续 | 两轮continuation disabled，旧有效预算0，通知读仍成功 | 新有限预算到期及真实额度恢复的运行观察 |
| 不影响其他项目/Session | 只改V4原label/私有依赖/绑定；native预检仅当前线程 | 后续副作用继续按同范围核对 |

这张表是证据快照，不是新的运行状态库；结论仍是“调度已恢复，完整自动协作待验”。

## 第一个真正新通知：02:40自然周期，活跃会话投递

[运行](first-delivery/scheduled-run.json)于2026-12-03 02:40:05.347新加坡开始，读全
131条，只选择7354742608，02:40:09.018结束。旧代码hash保持，未手工kick或发送。
[通知](first-delivery/notification.json)绑定原当前线程与同一正文SHA256：
`d6c9cc468736a75c4e93c66d940959690f70f98c52c41630a28f2c5c260a319b`，
created02:40:09.010、native accepted02:40:09.013。桥进入active/steer分支并记录
expected_turn/turn_id；未另存投递前thread/read原响应，**不提供idle唤醒证据**。

该运维通知随后真正进入模型输入；模型核对原通知/绑定/指纹后于
**02:40:43.013**调用原受审helper，生成[真实模型ACK](first-delivery/model-ack.json)。
投递程序没有代写，未拿前台读取充当通知。原35份历史ACK未改，本次只新增1份。
ACK说明模型接收，不代表处理完成；处理回执和下一周期去重须继续另取证。

本轮continuation记录为deferred（Advisor优先），配置仍disabled/owner_paused，
历史7次activation未新增，有效研发预算0。只记一次active通知周期；空闲唤醒、
连续第二新意见闭环、后继无重投/无二次ACK及云端+7实测仍待。下一自然计划02:55。

## 03:40第二次自然新通知：后继去重已证，精确空闲唤醒仍待

[逐轮原记录及ACK](second-delivery/)覆盖02:55、03:10、03:25、03:40，没有缺失
计划轮。前三轮均132条/pending0/continuation disabled，未重投02:40事件；之前29份
通知ACK哈希全部不变。03:40读134条，两个真正新事件7356483811和7356498747
在同一周期处理，不能计成两个连续周期。历史研发activation仍7、ACK仍7，预算0。

第一事件于03:40:09.249进入queued，返回“only this event may be queued; other
entries take precedence”；第二事件于03:40:09.268由active/steer接受。两条均真实
进入模型输入，由模型于03:41:09.541和03:41:09.616分别ACK。第一原通知仍queued，
真实ACK是独立收到证据，不能将原transport记录补写为accepted或重复投递。

事后原生只读显示前turn completed、当前turn inProgress；源码分支说明第一条
曾观察idle后queue/add，但未保存投递前thread/read、queue/list原响应，也无成功
queue/start回执。队列不匹配亦可能来自客户端已消费，不能断言存在其他用户条目，
不能区分客户端自动消费和broker启动，更不据此宣称恰好一次idle唤醒。独立子代理
只读核查确认这些证据限制。本轮无人工发送/kickstart、新Session或研发激活。

Advisor7356498747对首个active闭环的限定GO已接收；新一次实际接收/处理和下一轮
去重分列。两次有新通知的周期不相邻，完整运维验收仍未通过。下一自然03:55。
生产result的remote_head引用历史v4/design；PR13对象另行核对，不混用两个版本。

## 新候选：建议通知与已关闭journal保全

实现`11ba560c0d8b1eb56bf31aed99eee4cd9ecad305`，是在原6940b176静态GO对象上
新增的独立范围，不能沿用原GO。只改变poll源码与相应测试/说明：

1. 两个明确角色“协作建议”“交付推进建议”，使用原作者/零缩进角色解析，直接
   进入原通知通道，不要求先有请审。对象固定unbound，正文中的SHA不升级为代码
   评审对象；原native正文哈希、实际ACK与处理回执去重不变。通知不是研发授权，
   未处理建议仍阻断续做，不自动生成outbox或发言。
2. 已published且同一公开回执仍在的operation直接保持原数据；数据无变化不写盘。
   未知POST/启动继续保留原ID核对，不重发、不换ID。新增测试比较原字节及mtime。

| 证据 | 实际结果 |
|---|---|
| [修前](before/stdout.log) | 同一新增测试集合95方法，6失败，0异常/跳过，exit1 |
| [修后](final/stdout.log) | 95方法全通过，0失败/异常/跳过，exit0 |
| 旧broker断言 | 两轮各38通过，单列不累加为互不重叠产品场景 |
| 公开历史回放 | 全124条，pending/orphan/unclassified均0；新意见已前台回执，不制造通知 |
| 隔离 | 两轮各9项canary通过；源码/冻结输入不变，无宿主候选导入或真实供应商调用 |
| [输入绑定](final/commit-binding.json) | 10个源码/测试输入逐blob匹配实现SHA |

复用原固定Seatbelt外壳，仅迁移本机路径和公开事件fixture/预期。候选只在冻结只读T
和独立可写C中执行；API/native为fake。源码测试覆盖通知选择、引用/外来作者拒绝、
去重、建议不触发POST/ACK，以及现有网络失败、未知投递、锁、旧绑定ACK/预算门禁。
这不是本机真实断网、整机重启、旧机复活或非作者工程验收。

公开日志仅替换私有路径，`raw_logs_sha256`指私有原件而非脱敏副本。部署将另给精确
文件/哈希、回退与批准记录；原生产通知桥不变。此处不执行部署、不延长预算。

Owner随后明确要求subagent并行；未编写此修订的独立执行上下文完成
[非作者核查](independent/README.md)：全新T/C内95方法、38旧断言、9隔离检查和
另编8项跨层探针通过，10输入绑定同实现。核查范围未发现阻断缺陷，未变生产。
[精确部署请求](DEPLOYMENT_REQUEST.md)只含两文件哈希及可保留新ACK的回退方案；
新Advisor静态复核和Owner部署批准仍待，不将独立fixture通过升级为live验收。
