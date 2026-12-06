# 有限原授权的真实页面确认（2026-12-06）

状态：首轮实际运行2项通过、1项测试取证失败；准确修订待审查和复跑，尚未交付。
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

首轮 `17aa8a64cbdf8e5159dee855fed80d1477f8d879` 已先获得准确SOURCE/DOMAIN GO。
实际批准与重启两项通过，过期确认已观测实际原生409，但 `response.json()` 取正文失败。
原产品bridge拒绝非200后abort，不保证DevTools还能读取body；不能把这项失败改称通过。
[失败原件](failures/author-r1/RESULT.json)保留2pass/1fail、真实合成grant已产生、完整harness
清理未证；外层容器exit1且独立确认停止删除。修订只增加原运输层原样委托的窄观察，
保留真实409、原handle/confirm、原错误字节与Store/请求链检查，不改产品拒绝行为。
