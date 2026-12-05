# WP-302：可信观测接入后的本地无副作用恢复

实现：`b5a28b8f1fab59a1b34c18f2869e6cf9c8a4cbd3`。这是新的产品评审对象，
不继承6940b176的broker GO、32752eb的三慢路径GO或d9db2ba的规程/配置GO。
独立静态复核与非作者执行均待回；不标WP-302或Alpha完成。
完整受审交付`a2c66959492748e27d37984dda4233ba0e6b6811`已由
[7350394347](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7350394347)
请求复核；本事件链接回填不改变受审代码或测试输入。

原先provider invocation保全只能撤权、保存unknown检查点，没有接回可信恢复观察的
事务入口。新增`RecoveryController`只供受信应用装配：原任务已保全/撤权，原invocation、
Store身份、epoch/token、配置/意图/契约、旧检查点与unknown必须准确匹配；外部
observer必须两次返回同一份准确绑定的、执行域永久封闭且全部写者停止及无外部副作用
的观察。普通主进程退出、PID消失、模型输出与字典不能提供此证明。

本轮**没有实现或部署真实执行域观察器**。测试观察明确为synthetic_fixture；不把调用
接口或观察哈希当操作系统证明。此路径只接无声明外部副作用、仅原provider unknown、
实际无外部效果的任务；额外unknown、已生效或不明外部动作拒绝，不发起外部对账写操作。
准确接口与受信装配要求见[Adapter说明](../../../../framework/adapters/README.md#trusted-reconciliation-of-a-local-only-invocation)。

观察和文件工作在共享Store锁外，目标工作区有非阻塞互斥；最终相关元数据重核后只
合并本任务，保留同池心跳/撤权。旧launch reservation、unknown检查点与原观察请求保留，
新最终检查点可走既有更高fence的claim/restore。恢复回执不授执行权、不作工程accepted。
原operation丢回执或接管后重读不重做观察/生成检查点/启动供应商；换ID不能重复恢复。

## 作者实际验证

| 运行 | 数量 / 结果 | 用途 |
|---|---|---|
| before | 1，1异常 | 缺少恢复集成模块，保留原始反例 |
| initial-integration | 1，1异常 | 恢复到接管时，旧保全夹具改了未授权路径；范围拒绝正确 |
| first-expanded | 15，2失败、1异常 | 修正缺保全时提前登记终态的产品顺序；另修外部效果授权及三态能力夹具预期 |
| fixture-correction | 16，1失败 | 测试Store ID不合法，先被schema拒绝；改成合法不同ID后重跑 |
| targeted | 16通过 | 恢复/失败关闭/并发与一次交付专项 |
| regression-adapters | 180通过 | 既有Adapter、三慢路径与调用/保全/监督回归，不含本专项 |
| regression-lifecycle | 169中166通过、3跳过 | 生命周期、本地Store/Git/恢复回归；既有嵌套Seatbelt限制 |

最终三个集合不重叠：**365项，362通过、3跳过、0失败/异常**。前四轮不累加。
端到端断言包括真实隔离固定子进程和Git目录、dirty/untracked保全、旧token失效、
新token由1升2、一次逻辑交付、重复提交拒绝；交付仍`accepted=false`。
专项还覆盖错误/变化的观察、额外unknown、丢回执重读、篡改检查点、晚到写者、
相关状态冲突、同工作区竞争、慢观察不误停独立Worker、慢采集期间真实撤权及时生效。

每轮10项A01边界检查通过。无宿主候选导入，无认证/发布权限与网络，真实供应商
调用0。112个依赖文件逐个对照既有冻结副本，未下载/安装依赖。最终每轮的
`commit-binding.json`逐Git blob核对测试冻结输入与上述实现；启动时HEAD是旧提交，
不能拿它代替实际输入。失败轮次保留其模块/测试原字节，方便准确追查修正。

[SUMMARY.json](SUMMARY.json)为计数和运行索引；各目录有原始输出的脱敏副本、
固定隔离外壳、启动清单、输入/输出指纹及publication-manifest。只替换仓库绝对路径和
新旧HOME路径。原件保存在既有broker的`wp302-evidence/owned-recovery-20261202/`，
没有新PMO状态库。1012份历史journal/ACK指纹不变；本轮是前台工作，无通知ACK。

仍待：独立源码复核和非作者实跑、真实且准确准入的sealed-domain observer、带外部
效果的幂等对账、原生launcher/双供应商执行、完整Lite用户流程及Alpha验收。原自动
预算有效剩余0，轮询/续做仍停用；未合main、发布、部署或新增费用。
