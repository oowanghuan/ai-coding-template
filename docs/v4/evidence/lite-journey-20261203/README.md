# WP-303：从三个用户字段准备首个文案工作包

这是首任务的准备步骤，**不是完整S12-Alpha、真实Worker或Lite Alpha验收**。
Owner要求并行推进产品后，开发上下文`lite_journey`沿OD-09实现；下述作者记录来自
该实现者，不借subagent身份宣称非作者验收。另一只读上下文的工程复核另见
`independent/`记录；主会话保留项目写责任。

## 实际补齐的入口

`scripts/v4_lite_task.py`读取用户的三个字段：目标`goal`、允许修改的准确文件
`allowed_paths`、包含正向/不可改变条目的`acceptance`。复用现有安装、Store只读
检查与协议验证，生成`planned`工作包，不要求用户手填哈希、规范版本、角色表、
租约、执行者或Assignment。入口只打印草稿，**不把草稿登记进Store**，不初始化
项目、不创建PMO库、不自授授权或启动Worker。

当前有限范围是已经接入的Lite Git项目内`docs/`下准确的`.md/.txt/.rst`文字文件。
新任务沿用现有协议`kind=spec`，不新增未经评审的`document`协议类型。风险保守
标为medium建议且`risk_assessment=unconfirmed`，扩展名不能证明低风险；授权、
执行者、评审者、Assignment均不填造，原状态文件的字节与mtime保持。

生成的GOAL/REQ标签也仅是草稿引用，不声称目标或需求实体已经登记。`authority_written`
仅表示不写权威state；复用`Store.inspect`时可能创建缺失的`.ai-org/lock`互斥文件，
结果的`operational_files_created`单列其观测。实际CLI示例中的锁原已存在，所以该次
项目新增文件为0；缺锁另有明确的创建/记录反例，不泛称整个项目永远零写入。

工具从实际HEAD、原权威revision/指纹、已安装并准确登记的guide版本与真实文件
字节生成WP ID和元数据；已有脏文档与新文件分别观测，不把HEAD当作脏文件内容。
建议检查仅有当前真实Git项目支持的`git diff --check`和用户验收条目核对，标记
全部not_run。前者只覆盖tracked diff，不覆盖未跟踪新文件或语义正确性；没有
项目测试命令发现或执行记录时，`test_results=null`，不编造“0失败”等通过结果。

在**受审执行边界内**，入口为：

```text
python scripts/v4_lite_task.py --root <existing-Lite-project> --request <request.json>
```

本轮没有将此候选提升为凭证宿主可执行工具。上述命令实际运行于A01冻结源码夹具，
不是要求在当前带凭证V4仓库运行。实际三字段输入见[request.json](final/request.json)，
真实CLI结果见[stdout.json](final/stdout.json)，[交互记录](final/interaction.json)记录
exit0、准备步骤确认数0、项目新增文件0、模型调用/Worker启动0。确认数只针对本次
只读草稿步骤，不能替代S12完整旅程的总确认数或最终用户结果确认。

## 作者实跑

| 运行 | 真实结果 | 输入和范围 |
|---|---|---|
| 初轮 | 8方法通过、0失败/异常/跳过 | 首版入口、真实Git/bootstrap/CLI、越界/授权/链接/guide/authority变化 |
| 中间 | 10方法、后继11方法分别通过 | 补读取期间scope变化/非法输入及缺失mutex创建观察；均非最终版本验收 |
| 模板反例 | 12方法中出现5条失败子例，exit1 | 在初版产品上复现模板字段/策略被继承，原件保留 |
| 最终 | **14方法通过、0失败/异常/跳过** | 修复独立复核指出的3项缺陷，新增模板/journal/父目录变化断言 |
| 每轮隔离 | 10项canary全部通过 | 无凭证/网络、父目录/源码只读、其他进程信息拒绝、独立C可写 |

各轮不累加为不同场景。最后集合验证了：只读草稿重复生成一致；草稿放入
现有snapshot后仍符合原协议；CLI确实只需request/root；路径穿越、目录/通配符、
代码/配置/规则文件、symlink/hardlink/可执行文档、伪装授权字段、陈旧guide、同revision
权威变化和读取期间文档变化均拒绝，且原项目权威未改。独立复核实际发现：模板可能
携带执行/交付字段，安装journal可能在读取期间变更，原不存在的scope父目录可能变为
普通文件。最终源码严格拒绝非初始模板/策略，末次重核完整journal及scope父链；旧版
独立5探针中3失败的证据由非作者保留，不能拿旧11项全通过掩盖。

复用原固定macOS Seatbelt外壳，仅换取证目录、冻结输入和测试选择。所有候选导入
及Git/CLI子进程都在新T/C隔离域内；宿主只做标准库冻结与记录，没有候选模块导入。
112个依赖文件逐一匹配既有冻结清单；各轮冻结输入与源码前后不变。原件持久保存于
既有broker的`wp303-evidence/lite-journey-20261203/`，没有临时路径作为唯一证据。
公开日志仅替换私有路径；result中的raw日志指纹对应原件，不能用于校验脱敏副本。

[最终日志](final/stderr.log)、[边界与计数](final/stdout.log)、[输入清单](final/input-check.json)。
运行时三个候选文件尚未提交，因此`repository_head_at_run`只是当时HEAD，不是受测
候选提交；Lead提交后需要按清单逐blob绑定，不能把本轮测试自动套到后续修改。

后续已提交实现`9ffdb181ebf84e7fd7bbb729eda301afa38de3d6`，
[作者65输入](final/commit-binding.json)及
[非作者65输入](independent/final/commit-binding.json)均逐blob匹配该SHA。
[独立报告](independent/README.md)记录修前5探针3失败及修后14方法+同5探针通过；
失败轮冻结输入保持，但作者随后整改使工作树源码变化，因此明确保留
`source_unchanged=false`，不声称失败轮整个工作树稳定。

## 尚未完成的明确边界

- 本入口没有实现草稿登记或复用既有执行授权；这些需要原Store中的准确受信事务，
  不能靠手改JSON或复制旧授权串通。它只减少准备工作中的手填字段。
- 尚未接入首真实Codex/Claude Worker、工厂准入、全部写者停止证明、额度恢复或
  一次逻辑交付。原固定demo/首交付Gate未改，其历史GO不自动扩用。
- 不从本次准备步骤推导S12低风险完整轻量旅程或高风险执行门禁通过。风险建议
  未确认，真实执行仍必须经过现有授权、能力、预算和A01准入。
- CLI的request是普通受限JSON输入而非权限令牌；root须是已有受信本地安装，路径
  检查不认证其拥有者，也不保证任意攻击者控制的root天然安全。读取期间一致性
  检查只保护此草稿观察，不产生持久执行权。
- 未调用真实供应商、部署、发布、合main、新增费用或改通知预算。
