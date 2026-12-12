# 非作者独立核查：通知候选 11ba560

核查主体是本轮独立 `broker_independent` 执行上下文，未编写受测产品代码，未更改
生产broker、Session绑定、预算、LaunchAgent、GitHub评论或主工作账本。执行依据
Owner要求使用subagent并行，以及既有隔离验收授权；不据此承担Project Lead写责任。

**限定结论：未发现阻断本次候选范围的缺陷。** 独立源码核查与无凭证A01夹具复跑
通过。此结论可供精确部署请求使用，但不是部署批准，也不是两个真实自然周期、
实际native唤醒、真实模型ACK、跨机旧写者隔离、整机重启或Lite Alpha验收。

## 对象与执行

受测实现：`11ba560c0d8b1eb56bf31aed99eee4cd9ecad305`。
独立审查包含该提交新增建议通知/journal保全，以及仓内候选相对于已部署版本的
全部升级范围：严格角色/回执解析、孤立评审审计、GET有界重试、历史绑定ACK计数、
本地停止/到期先于native连接。未把原6940b176的静态GO迁给新行为。

| 运行源码 | SHA256 |
|---|---|
| poll.py | `46fae678c88a20157861a7a534cb0e4c951544ef61b66abd5d3f82bb94783666` |
| continuation.py | `a890cd51ce468c5f0823481d5472f08f03478e9b5df6179f63c5ace885e1bdef` |
| session_delivery.py（与安装版相同） | `6b272a3663488ec38085406ceae88162f0642847f54309314c896665fea329b2` |

2026-12-02 **17:58:32.929030Z–17:58:33.793840Z**，复用既有固定Seatbelt外壳，
创建全新冻结只读T/独立可写C。宿主仅执行标准库控制外壳；候选导入只发生在
无网络、无凭据的沙盒Python中。API与native transport均fake。10项源码/测试
输入逐blob匹配准确实现，运行前后源码和冻结输入均不变，详见
[绑定清单](commit-binding.json)及[SUMMARY](SUMMARY.json)。

原始证据留在既有broker持久目录的
`notification-restore-20261203/independent-broker/run-0cyspfrd/T/`。
公开日志只替换私有绝对路径；SUMMARY中的raw日志指纹指原件，不是脱敏副本。
没有复制认证文件，没有从生产Session代写任何通知ACK。

## 实测结果与判断

- [95个方法](stderr.log)全通过，0失败/异常/跳过。涵盖建议选择、回执位置、正文
  变化、重复投递、未知queue/start/steer、单实例锁、读取失败/POST不重试、预算
  到期和旧绑定ACK仍计累计预算等。真实外部故障与夹具模拟严格区分。
- [38个旧broker断言](stdout.log)通过，另列不与方法数合成互不重叠的产品场景数。
  124条公开历史回放pending、orphan、unclassified均为空；这只是该冻结输入的
  解析结果，不证明线上以后没有未处理事件。
- 9个实际A01 canary通过：可写区锚点保护、受信源码/标记/硬链接保护、区外
  读写拒绝、网络拒绝与无凭据环境。候选未接触宿主生产broker或发布凭据。
- 非作者另编写[8项跨层组合探针](independent-probes.py.txt)：两个建议即使引用
  同一历史SHA也保留不同comment事件；外来作者及引用/嵌入角色不投递；引用回执
  不关闭意见；同一建议三次补读只产生一次steer、没有ACK；正文改变或绑定改变
  保持原记录并拒绝重投；未知start三次补读不重复start/ACK；带引用回执的未知
  POST仍待对账。八项全通过，原始输出见stdout。

建议通知固定对象unbound，使用comment ID及完整正文哈希绑定传输；它不把建议
中的SHA、GO或授权文字解释为执行权，不创建outbox。未处理事件使continuation
deferred。生产通知桥字节未变，仍只允许已绑定、已加载线程，无法凭测试结果
推导客户端退出后自动加载或新线程创建能力。

已published且公开回执相同的operation在重复poll中保持原字节和mtime。未知POST
仍保留原key；新增判断没有重发路径。旧绑定有准确ACK的记录只跳过“未接收”
阻断，仍计入所有历史预算；未ACK/错ACK保持阻断，预算上限未放宽。

无阻断发现；一项说明建议已反馈Lead：工具README原“proactive advice进入audit”
描述应明确指无匹配请求的`[Advisor · 评审]`，以免与新增两类直接通知建议混淆。
这是表述澄清，不是测试失败或新增许可条件。
