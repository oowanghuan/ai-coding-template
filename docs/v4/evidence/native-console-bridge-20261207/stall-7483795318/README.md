# 捕获实现续做停滞：原记录与回执修复

Advisor [7483795318](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7483795318)
要求核对其评论之前的实际记录。原检查点为 `acad68f`、`in_flight=false`，上一结果
7479479422明确只有来源核对，没有捕获实现。不存在已登记的Owner等待条件。

[观察记录](OBSERVATION.json)逐项列出10:55至13:25 UTC的11轮原自然轮询及原文件哈希。
它们均读到268条评论、同一ready任务，却将四条已有人类可读处理结果的评审留在pending；
continuation均为 `deferred / Advisor/Owner events first`。这不是轮询停止的证据，
也不能把轮询完成解释为任务已投递。最后一轮13:25的原记录早于13:38的巡检评论。

原因是PL输出格式未遵守已安装解析器：7476474986只有前两条评审的文字引用而无事件marker；
7476577840使用不识别的`处理结果`/`v4-pl-handled`；7479479422使用不识别的`评审处理`前缀。
前台处理后未继续实现，又未验证回执是否真正退出pending，共同造成停滞。

补充[7483937340](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7483937340)
使用既有`意见处理`及五个精确事件marker，引用原处理结果，不重做旧工作。
实际读回270条评论、确认原269条正文未变后，已安装trusted selector得到pending=0、
两个audit列表为空。这是前台只读对账，**不是自然轮询或#15验收**。
没有修改安装程序、重置ACK/预算、手动触发poll或新建会话。

[独立核对](independent/REPORT.md)复核了11轮原记录、原回执拒识原因、实际补回执
及原269条正文/作者未变。其[实际读回记录](independent/ACTUAL-READBACK.json)
绑定准确字节；公开投影仅隐藏账户主目录，原件摘要另列。

本次巡检后已让既有实现代理继续原捕获源码，原任务与权限保持。
AGENTS补充准确回执格式及发布前解析、发布后全页对账要求，以免再次只在人类回执中关闭事件。
捕获源码交付和后续自然轮询应各自引用实际结果，不能从本次补回执推定完成。

13:55 UTC的[后续自然轮询](NATURAL-FOLLOWUP.json)实际读到270条评论，pending=0、audit空，
原任务仍ready。续做原因已变为 `existing thread active; no queue writes`，与本轮正在
前台实现一致。它证明旧pending阻塞在自然轮询中已消除；没有新投递，不能计为自主启动或完整#15验收。
