# 有限原授权的真实页面确认（2026-12-06）

状态：准确 `e22d3123f3054e883baacb38d8f398ceff3ef204` 三项真实浏览器/HTTP场景，
作者3/3通过、非作者独立复跑3/3通过，失败0。同三项独立复跑，不算六项覆盖。
本次自然续做选择已有 `wp303-browser-finite-approval`，沿 OD-09/11，不新增批准范围。

实际运行三个场景：页面确认可信 fixture 提供的原合成授权；正常关闭重开不重批/续期；
已经过期的原授权被拒绝，保留原请求和尝试链，Store 不新增授权/操作。
复用 `ConsoleBootstrapTests.setUp/request`、原浏览器确认 helper、原 Store/ConsoleBootstrap/
ConsoleServer；只新增固定测试 harness，产品实现不改。浏览器仅传原 handle 和 confirm，
actor、decision、路径、scope、CAS、expiry 均来自可信合成 fixture。

[固定输入](input-manifest.json)共66文件；[控制器](candidate/run-browser-tests.py.txt)与
[前置检查](candidate/container-preflight.py)沿用上一包已固定本机 Docker endpoint、无网络、
非root、cap-drop ALL、no-new-privileges、只读输入/根、2CPU/2GiB、独立CID journal/清理。
镜像固定 `sha256:c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4`，
不下载/构建新镜像；仅容器内部18843/18845/18846，不发布宿主端口。Chromium内层sandbox
明确关闭；外层容器才是本次已独立准确核对的隔离边界。原失败M5/B1结论不变。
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

## 实际结果与范围

[作者原始结果](author/RESULT.json) · [作者输出](author/stdout.log) ·
[独立报告](independent/REPORT.md) · [准确执行前审查](reviews/r2-source-execution-approval.json)。
固定66输入及产品字节未变；Chromium156.0.8078.4 / Playwright1.64.1 / Python3.12.3。
每次39前置检查通过、容器/控制器exit0、stderr空，3浏览器/3服务线程/4bootstrap关闭，
实际观察到的子进程全部退出，自有容器停止删除。含首轮失败共三个测试容器均清理。

| 场景 | 实际证据 |
|---|---|
| 原有限合成批准 | 页面native POST仅原handle+confirm；原operation/actor/intent/result/CAS、grant scope和expires_at逐项核对，Store只增加一次批准 |
| 正常关闭重开 | fresh=False读取同Store/bootstrap，原请求/回执/grant/expiry/请求链原字节不变，页面只读，不重批或续期 |
| 已过期原批准 | 原生409与原运输层固定错误原字节对应；Store无新增操作/grant，原请求不替换，尝试链追加保留；页面及重开后仍禁止写入 |

批准来源是原固定合成fixture，非项目真实业务授权；页面没有决定actor/scope/CAS/期限。
过期反例仅验证确认前已经过期；不声称校验与提交之间的竞态覆盖。此后正常重开只读保留
失败尝试，不是进程中断/未知效果的完整恢复。没有Worker、provider、工程签认或Store验收。
因此当前能证明的是合成页面草拟/登记/有限批准与正常恢复；执行/导出/独立Gate、真实CLI、
异常恢复及完整可操作前端仍未交付。该容器域无宿主服务入口，不能给Owner完整流程URL。

本次由16:25自然轮在204条评论不变时选择已有Ready项，原生收到新turn与匹配ACK，随后
完成源码、修复、准确非作者审查和独立运行交付。它是一次有限无新评论续做成果；broker
没有显式queue/start accepted的原回执，启动机制仍未归因，完整S15/额度恢复不能据此关闭。

发布前再次完整回读Issue #3为205条（原204条未变）。新增Advisor7460828804限定签认
上轮97261f4五项；本次前台处理继承该准确结论，未重复旧测试或把GO扩展到当前三项。
本次自然选任务时的204条观察与稍后出现的评审分开，不声称整段期间无人发过评论。
