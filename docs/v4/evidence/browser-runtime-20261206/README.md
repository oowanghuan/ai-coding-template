# 有限真实浏览器旅程（2026-12-06）

Owner在连接桥16项实际通过及Advisor签认之后要求“你继续”。本增量沿既有OD-09/11
继续首个真实浏览器旅程：原生握手、两类非法来源拒绝、草拟/登记和正常关闭后恢复原记录。
不提供授权、Worker执行或供应商回调，不声称完整前端或异常恢复交付。

当前：**5项真实浏览器/HTTP场景，作者5/5通过，非作者独立复跑5/5通过，失败0**。
受测运行包`97261f4311eb5be01e9539c315f96d95f20c2851`；产品源码未改。
[作者结果](author/RESULT.json) · [原输出](author/stdout.log) ·
[独立报告](independent/REPORT.md) · [实际页面截图](author/registered.png)。
同一套5项复跑，不算10项覆盖；39项运行前检查另列。

| 实际场景 | 核对结果 |
|---|---|
| 页面首次连接 | Chromium原生fetch、正确同源与能力，fragment清除，真实服务200 |
| 不透明来源反例 | sandbox srcdoc原生请求，服务实际收到null Origin，无capability，返回403，controller未调用 |
| 外来来源反例 | 原生跨来源请求，服务实际收到18744来源，无capability，返回403，controller未调用 |
| 页面草拟/登记 | DOM填表点击；草拟不改Store，登记原operation/CAS恰一次，保留真实回执 |
| 正常重启恢复 | 关闭后重开，同Store/bootstrap/原输入，字节与原回执一致，不自动重放 |

实际Chromium156.0.8078.4、Playwright1.64.1、Python3.12.3。两次均外壳/容器exit0、stderr空、
输入未变；各2个browser/2个bootstrap/3个服务线程完成关闭，观察到的子进程全部退出，容器
停止删除确认。作者与独立使用不同容器、不同合成Store，独立原始证据另存。

前三次失败保留：[R1](failures/author-r1/RESULT.json)、[R2](failures/author-r2/RESULT.json)、
[R3](failures/author-r3/RESULT.json)。R1/R2旧no-referrer反例实际发送合法同源请求、返回200；
没有生成预期null。R3真实服务已拒绝null请求，但自动化接口请求头断言失败。
最终测试保留原产品CORP响应保护：两种no-cors fetch均在脚本侧rejected、浏览器接口报告Origin
为None；以实际浏览器请求事件和原服务实际收到的头/403判定，不填造expected值。旧helper
断言保留为历史失败，不改判pass。前三个容器均清理，harness未完成的完整清理签认保留false。

**范围限制：**没有确认有限授权、启动Worker、执行/导出/独立Gate；没有真实供应商/两CLI，
没有未知效果或额度恢复。正常关闭重启不是故障恢复。两个拒绝反例均无capability，不宣称
有效capability+null的真实浏览器覆盖。旧源文件的prepared注释是准备时快照，实际已跑及未跑
范围以本表和固定结果为准；不把整个原测试模块标成全通过。#15与完整Lite/S15继续开放。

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
最近四次自然轮询14:55/15:10/15:25/15:40 UTC均出现同一错误；15:55自然轮已实际恢复读取20项，看到1ready/15done/4blocked；原会话活跃故deferred且未写新队列。
见[独立自然轮核对](ledger-recovery/REPORT.md)。这里只证明任务检查恢复，不证明空闲自动启动或S15。

新负向用例还保留产品CORP:same-origin：脚本fetch可因响应不可读而拒绝。只读观察层原样
委托真实运输层，记录固定POST的来源/有无capability/原返回status；必须有实际浏览器请求、
恰一次原服务403及controller零新增调用，不能用fetch错误或CSP/LNA阻挡代替服务拒绝。

## 后续与发布前检查

本有限任务已完成，台账为16done/4blocked/1ready；下一项为既有固定合成批准的页面确认，
不是Worker执行或通用批准入口。须先冻结新harness并另行准确审查，保留原operation/CAS/期限、
过期拒绝与重启不重批。 [最终21项解析检查](final-ledger-parser-check.json)通过；该检查是
手动只读消费端验证，不能冒称随后自然轮已读取最终文档。
