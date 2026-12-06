# 有限真实浏览器旅程（2026-12-06）

Owner在连接桥16项实际通过及Advisor签认之后要求“你继续”。本增量沿既有OD-09/11
继续首个真实浏览器旅程：原生握手、两类非法来源拒绝、草拟/登记和正常关闭后恢复原记录。
不提供授权、Worker执行或供应商回调，不声称完整前端或异常恢复交付。

当前：**原生首次连接已实际通过，完整5项尚未通过**。两次准确运行的39项前置检查通过，
均在旧null反例断言失败并确认外层容器清理；harness未完成的清理签认不冒充通过。
[R1](failures/author-r1/RESULT.json)、[R2](failures/author-r2/RESULT.json)及原输出保留。
R2实际观察Chromium156.0.8078.4发送同源Origin/HTTP200，旧no-referrer反例未生成null，
不是服务放行了null请求。新r3改用真实sandbox srcdoc不透明来源，必须观察null/403且
controller未调用。新反例明确无capability；不声称覆盖有效capability+null组合。
旧helper断言保留，未把两次失败改判pass；准确r3独立审查后方可运行。

## 运行包

- [环境](environment.json)：官方Playwright Python 1.64.1 Noble/Linux ARM64；基础镜像按digest固定。
- [Dockerfile](candidate/Dockerfile)：只含第三方依赖，不含候选源码；9个二进制wheel先下载并
  [固定hash](wheel-manifest.json)，依赖镜像构建使用network=none。宿主未安装这些Python包。
- [控制器](candidate/run-browser-tests.py.txt)：复用现有固定本机Docker endpoint、空配置、
  clean env、效果前journal、准确CID清理；author/independent各独立一次，失败不自动重试。
- [前置检查](candidate/container-preflight.py)：仅成功后同一容器PID加载固定harness。
- [固定输入](input-manifest.json)：63个文件，宿主私有快照只读；不挂载仓库、HOME、凭据或Docker socket。
- [浏览器harness](../../../../tests/console/browser_runtime_journey.py)：复用真实ConsoleBootstrap、
  ConsoleServer、原Store和现有浏览器helper；native fetch/DOM，无响应替换、请求头注入或路由拦截。

容器固定network=none，只在内部127.0.0.1使用18743/18744/18745，**不发布宿主端口**。
非root、cap-drop ALL、no-new-privileges、只读根与输入，2CPU/2GiB/pids256，tmpfs1GiB、
私有shm256MiB；外层attach截止180秒，之后独立核对停止及删除。保持Docker默认seccomp。
Chromium内层sandbox明确关闭；隔离依据是独立核对的外层容器，不能将该参数冒充浏览器沙盒通过。

正常重启必须先关闭浏览器、join服务线程并释放bootstrap，再用fresh=False、同一Store/
bootstrap/原请求、新浏览器上下文/能力与固定新端口恢复。原端口不立即复用，避免TIME_WAIT
影响；不更改产品socket策略。原操作回执、Store版本、请求链字节实际比较，不只看页面提示。
输出包含合成Store与请求链原字节及hash；capability、Authorization、初始fragment不记录。
页面截图通过有界base64 stdout导出；不依赖停止后读取已消失的tmpfs。

官方依据：[Playwright Docker](https://playwright.dev/python/docs/docker)。镜像附带浏览器与系统
依赖，Playwright Python包另行安装；本运行包的最终镜像ID独立固定，外部下载与候选运行分开。

## 同时修复实际任务台账解析失败

[安装版解析器检查](ledger-parser-check.json)记录修改前`invalid canonical lifecycle`、修改后通过。
三条有限任务误写state=done，改为已有准确GO支持的accepted；bridge16的授权引用使用解析器
已注册父范围OD-09，实际OD-12授权仍在next_action/§16.67/Owner决定保留。未扩大授权、修改
安装broker、续做预算或ACK。此检查只调用现有可信解析函数，不运行候选或手动触发poll。
最近四次自然轮询14:55/15:10/15:25/15:40 UTC均出现同一错误；推送后须另观察自然轮是否恢复。

新负向用例还保留产品CORP:same-origin：脚本fetch可因响应不可读而拒绝。只读观察层原样
委托真实运输层，记录固定POST的来源/有无capability/原返回status；必须有实际浏览器请求、
恰一次原服务403及controller零新增调用，不能用fetch错误或CSP/LNA阻挡代替服务拒绝。
