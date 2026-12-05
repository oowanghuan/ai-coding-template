# WP-303：通用文档质量衔接

准确实现 `dcc896f3240c89f35d5237e17831695deb750ef2`。作者 `/root/native_readiness`，
非作者 `/root/independent_issue15`，Project Lead集成。本项由原调度04:25 UTC从
任务状态选择，04:28:14模型实际收到并ACK；全153条评论与前次正文一致。
[运行原件投影](natural-pulse.json)记录queued、入队后busy、没有broker start，
不能称为精确空闲启动证明。ACK与下述实际交付分别记录。

`framework/lite/quality_handoff.py`把已审文档导出capsule和独立指定的验收预期
连接到既有 `quality-plan/1`。调用方提供准确binding/capsule/oracle/collector指纹，
函数核对WP/revision、真实Git对象、manifest、文件字节与模式，要求非空必需检查，
拒绝跳过和伪造结果字段。不执行任务、不写文件、不签认、不改变Store验收状态。
这些指纹必须来自受信控制器；候选自行计算哈希不能证明评审、时效或OS保护。

作者9项方法通过，83项源码输入与准确实现逐Git blob绑定；原运行时HEAD在新文件
提交前为d99e785，原件保留，后提交绑定单列。实际正反两条合成链从任务登记/授权、
claim、固定子进程、submit/release、通用export到真实Git capsule、新helper、既有
collector/Gate均跑通：正确文档passed，内容错误但合法提交的文档failed。两条均
保持原authority字节，未产生工程签认。另2项已有Gate拒绝检查是合成fixture。

非作者冻结准确SHA，9项原方法+6项独立反例通过；82项源码、112项依赖固定，
10项A01检查通过。独立再次完成两条真实隔离Store/export/capsule链，使用独立
预期文本；固定collector实际收集正确和错误输出，另一必需skip负例没有启动子进程。
随后独立A01 Gate的9项检查分别验证真实positive/negative/skip及错误pin、run、
revision、改oracle、unknown、假称pass的拒绝。unknown为明确注入的内存fixture，
不是崩溃恢复实证。见[非作者报告](independent/README.md)和[作者证据](author/README.md)。

候选helper和Gate仅在无凭据A01执行；宿主只运行stdlib编排及既有独立审定collector，
其SHA256仍为 `f4ad7874c7dc9415f4dc0d1d26f2d4d095b42ef7580b786152f0886452d9ab6f`。
公开脱敏字节与私有原件哈希分别记录，路径脱敏后的计划不能冒充原机可直接复验的
哈希对象。无真实供应商、Docker探针、生产提升、费用、main合入或发布。

独立GO只覆盖本质量衔接组件。`wp303-quality-handoff`完成后解锁原依赖项
`wp303-quality-cli`；本轮没有实现下一CLI事项。自然连续两任务交付、空闲启动、
真实额度恢复、双CLI及完整Lite仍未验收，#15保持open。
