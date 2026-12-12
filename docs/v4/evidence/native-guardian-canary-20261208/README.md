# Guardian 真实验证准备：尚未执行

本记录属于同一个 `wp303-native-first-delivery`。目标是解除首次真实任务质量检查中的
父进程退出后活写者未及时停止问题，随后回到原安装、网页首任务和独立验收链。
不是另建 Runtime，也不是网站交付或 Store 验收。

## 已准备的具体内容

固定 manager、gate-EOF 负向 harness、三份仅改变固定 ROOT 的 launcher，以及复用原机制的
installer/remote-phase 已冻结在原私有证据目录。原 r3 产品源码及其 110 项双轮测试不变。
主包 14 项和发送器新增 10 项 mock 契约方法共 24 项，均为 **NOT_RUN**；
真实 guardian 运行次数为 **0**。

原 SOURCE manifest：`03295773e253d4a4a8fc5bfa7fa16234c71d04e518e54d3527e74586ee8d401c`，
80 项文件；安装清单包含 132 份固定文件、39 个目录，复用原 40 份 capture 输入。
这些是准备清单数量，不是已安装或已测试数量。准确 SOURCE 独立审查已通过，
见 [原审查投影](independent/review.json)，私有原件 SHA
`76ad9bd6ddddc76ede5619ac504fa6d2ff4c101fff8d312d3dae27a13de578db`。
结论仅为 `GO_EXACT_SOURCE_ONLY_NOT_RUNTIME`。

| 场景 | 必须实际观察的结果 | 不得替代的证据 |
|---|---|---|
| 正常完成 | 原 launcher/init/guardian 身份、原 pidfd、三份保留 FD、五份 guardian 原件、EOF/reap/退出与路径消失 | 六个合成隔离场景的通过不能当业务 oracle 通过 |
| gate EOF | 原 guardian ready 后关闭空输入 gate；原内层拒绝、subject 未执行、原进程退出与清理 | 不伪造正常任务结果或自动写入 Store 验收 |
| 父进程退出 | 从向原 launcher 发 SIGKILL **之前**计时，500ms 内原进程退出、EOF/reap；marker 停止且继续稳定 | 管理器补发终止信号、自然结束或 deadline 停止均不能冒充自动父死保护成功 |

真实 parent-death 场景会故意终止原 launcher；不存在的内层输出或正常 domain 不得补造。
保留实际拥有的流与磁盘记录，紧急 guardian 结果与正常完成结果分开。
任何 manager 补偿、缺失身份/记录、部分输出、超时或清理失败都使自动通过无效。

## 准备与运行边界

`candidate/templates/` 的时间、动态 pin 和独立评审字段刻意为空，不能激活。
SOURCE 审查不是准确宿主副本、输入、运行域及各阶段窗口的准入。
旧 local sender 仅作为前身引用，不能直接指向这个新包执行。两份固定发送器适配
已另行冻结，绑定准确 r1 源码和独立审查的真实只读远端对账原件；缺少原件则拒绝。
发送器 addon manifest 为 `50529a1e3b0b5f2751ee6fb0ba578580daf753806cab870872c639165e96b19b`，
14 项文件、10 项新增准备测试，准确 SOURCE 独立审查已通过，
见 [审查投影](local-senders/independent/review.json)，原件 SHA
`0dd3db2212064b52a3a4ca4910b8e245e43e2002fe0880cea365b4b1eeacdb6e`。
没有执行发送器或新远端观察。
完整 runtime inventory 前后两次读取的耗时尚未实测，不宣称真实执行窗口可行。
执行前必须核对当前网络、旧操作与写者、原输入、固定二进制及全部域约束。

原失败 `22690931abdbad7d3fe040b8d62744ba076a3397c2ee55456d06f18b218a66fd`
以及旧失败、PID/路径、未知结果和已消耗窗口保留。新修订源码的前瞻性验证范围不覆盖历史失败，
不得用换 ID、换路径、重试旧操作或延长旧窗口消除未知状态。

原安装 apply 包 `8d9e` 已过期；本地没有 sender 记录不证明远端无效果。
原只读 SSH 核查超时、退出 255、stdout 为零，未重试。
本轮只读本机路由显示 Worker 地址不属于当前直连子网、经默认网关；
跨网段可达性与远端状态仍 unknown。没有 SSH、远端安装、权限调整或网络服务部署。

## 公开投影与接续

`PUBLIC-PROJECTION.json` 区分私有原件与公开投影的哈希。这里只选取控制源码、输入清单、
无效模板和审查导航；完整嵌入式 installer、capture 原件及运行环境留在既有私有证据目录。
公开材料不是完整可激活包，不得拿投影哈希替换原执行 pin。

下一步对这 24 项的 mock harness/输入/隔离域准确独立审查后验证。
网络恢复后先对账原安装/Store 与已知操作，再考虑经过独立准入的真实 canary。
网页、真实首单、Lite、S15 和 #15 仍未验收。本轮应 Owner 问询实际检查原本机
`127.0.0.1:18743`，无对应监听，HTTP 请求退出 7/连接被拒绝；没有提供可验收的运行地址。
历史固定合成本地演示已运行过，但不能据此宣称当前服务仍在线，也不能把本地服务停止归因于 Ubuntu 网络。

Owner 新提出的跨人/跨账号目标漂移经验另由
[#16](https://github.com/oowanghuan/ai-coding-template/issues/16)跟进。
该 Issue 目前是需求与方案登记，不改变本任务范围，也不把局部验证准备算作整体交付。
