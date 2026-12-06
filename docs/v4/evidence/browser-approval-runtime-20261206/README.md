# 有限原授权的真实页面确认（2026-12-06）

状态：SOURCE 准备完成，准确独立运行边界评审中；本增量尚未运行。
本次自然续做选择已有 `wp303-browser-finite-approval`，沿 OD-09/11，不新增批准范围。

准备三个场景：页面确认可信 fixture 提供的原合成授权；正常关闭重开不重批/续期；
已经过期的原授权被拒绝，保留原请求和尝试链，Store 不新增授权/操作。
复用 `ConsoleBootstrapTests.setUp/request`、原浏览器确认 helper、原 Store/ConsoleBootstrap/
ConsoleServer；只新增固定测试 harness，产品实现不改。浏览器仅传原 handle 和 confirm，
actor、decision、路径、scope、CAS、expiry 均来自可信合成 fixture。

[固定输入](input-manifest.json)共66文件；[控制器](candidate/run-browser-tests.py.txt)与
[前置检查](candidate/container-preflight.py)沿用上一包已固定本机 Docker endpoint、无网络、
非root、cap-drop ALL、no-new-privileges、只读输入/根、2CPU/2GiB、独立CID journal/清理。
镜像固定 `sha256:c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4`，
不下载/构建新镜像；仅容器内部18843/18845/18846，不发布宿主端口。Chromium内层sandbox
明确关闭；外层容器才是本次待独立准确核对的隔离边界。原失败M5/B1结论不变。
作者/独立角色各一次；任何失败保留原件，修订需重新审查。测试不是Worker、provider、
完整前端交付、故障恢复、Store工程验收或S15；过期场景不声称跨校验窗口竞态覆盖。

[自然脉冲分层证据](pulse-observation/REPORT.md)已证明无新增评论时选任务、原生新turn和
实际模型ACK；broker未保存显式queue/start accepted，启动机制归因未知。ACK不是完成。
