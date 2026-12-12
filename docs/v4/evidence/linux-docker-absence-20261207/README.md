# Docker absence 协议：四源码七处窄修

受审源码：`c5448078c19cfb6d09a6bccf04642a6ac3292d34`。
本项只完成SOURCE修复；**24项新测试prepared、0运行**，旧65项测试文件不变。
非作者准确结论见[independent/REPORT.md](independent/REPORT.md)。

## 实际触发原因及修复

[原只读观察](../linux-quality-recorder-domain-20261207/bootstrap-admission/DAEMON-READONLY.json)
证明原Docker的container错误为小写，image错误带daemon前缀。原固定helper严格匹配旧格式，
因此执行前即被判NOT_ADMITTED；bootstrap尚未运行，没有失败执行后更换ID重试。

| 原调用位置 | 新SOURCE位置 | 数量 | 身份要求 |
|---|---|---:|---|
| bb80 helper cleanup | candidate/postprocess-runner.py | 2 | 原64hex CID / sha256镜像 |
| cde control retire | candidate/control.py | 3 | 原case、seed CID及镜像 |
| recorder case cleanup | framework/quality/linux_document_recorder.py | 1 | 原case CID |
| v1/v2 receipt consumer | framework/quality/linux_contract.py | 1 | 原terminal CID |

仅在整数退出码1、bytes stdout恰为 `[]\n`、有效原资源身份和完整已知stderr行同时匹配时确认不存在。
container支持 `error: no such object: <CID>\n` 与历史 `Error: No such object: <CID>\n`；
image支持 `Error response from daemon: No such image: sha256:<ID>\n` 与历史
`Error: No such image: sha256:<ID>\n`。拒绝bool/float退出码、截断、额外行、错ID/类型、
无效大小写、权限/daemon错误；不使用substring/strip/lower归一化。
旧完整消息仍可验证，但不能用另一合法消息替换原raw日志并绕过哈希。

旧cde/bb80包和原DAEMON证据逐字保留。新外部候选放在本目录，未安装到活动宿主路径。
产品recorder新SHA为 `49f6d5700f7ee6983b8c642ba32bdc85e64543278fe2d35e62f990cb55179b54`，
新control的RECORDER_SHA显式同步；[源码manifest](SOURCE-MANIFEST.json)记录新旧关系。
旧22输入manifest仍绑定历史源，不能拿它替代修订包的真实新输入冻结。
原root/run/case/phase未变，T/config/operation未创建；未知状态、原授权窗口不重置。

## 准备验证与限制

外层16方法：7个字节匹配正反例、4个真实retire函数配fake transport、5个从准确main中
摘取finally suite配fake依赖的cleanup回归。最后5项不代表完整main或实际容器运行。
产品8方法：recorder/consumer共同协议、v2原raw及Gate、legacy、unknown不重放、
v1双格式、v1/v2错误退出/EOF/身份/unknown、原日志哈希漂移。
这些未来使用明确synthetic daemon/文件/时钟；允许的 owned Git fixture也必须在准确隔离域。
本次只读AST/Git diff/哈希；没有导入候选、测试、实际Docker、bootstrap、recorder/checker/Gate。

下一有限项 `wp303-linux-docker-absence-validation`：冻结本24方法及受影响的原65方法
（共89），必要依赖和bounded harness，独立准确inputs/domain审查后才在既有缓存隔离域
运行作者与非作者两轮。旧65通过仍只属于旧源码；新依赖不能继承旧GO。
验证需保留raw失败、方法结果、原身份及cleanup，禁止实际daemon/checker调用。
原bootstrap继续blocked；验证后还需修订准确运行包/外部copy和runtime审查，
不会因本SOURCE GO自动换pin或激活。Owner无需重复OD09授权。
