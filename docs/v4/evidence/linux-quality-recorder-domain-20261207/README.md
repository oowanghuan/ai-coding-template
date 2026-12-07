# Linux 文档质量链：固定运行包准备

本项交付可独立审查的控制器、隔离后处理接口和冻结输入。状态为 SOURCE / PREPARED_NOT_RUN；本轮不运行候选、Docker、真实 recorder 或 checker，也不恢复已过期的网站。

产品源仍为 `0003bbb43519a8c466fe8e01c68bbf436e7aa3ed`。`188189f7a3ba8a7374774b4dc9dd5b2a2b84995d` 只修订此前测试夹具；原 64/65 失败与随后两轮 65/65 均保留。此前通过的是模拟 daemon 与合成回执合同，不是此处真实逐任务环境。

## 固定阶段

1. **bootstrap**：未来在获准的固定隔离镜像中，读取已保全的 12 月 4 日合成导出和独立 oracle，实际调用既有 Linux capsule builder，保存真实 Git 命令/对象和 Python 二进制观察。它不执行文档 checker，也不恢复旧 Store 或旧授权。
2. **外部初审与 prepare**：外部复核 bootstrap 输出并提供准确输入 pin。此后才开始唯一的至多 900 秒准备窗口；记录器复制固定 subject 和写拒绝占位文件到 never-started seed，获得真实派生镜像 ID。
3. **handoff 与外部终审**：隔离纯 helper 生成真实 plan；外部评审者提供最终 domain、trust、registration。真实 plan/records 不进入 checker 镜像。终审必须沿用原到期时间，不能因等待评审续期。
4. **record**：未来只执行固定 `document-acceptance` case；保存同一 CID 的 created/stopped 配置、原始 stdout/stderr、EOF、移除与不存在观察。实际 canary 返回值不符合明确集合就失败，不能把近似错误解释成成功。
5. **aggregate / gate**：冻结原 T 文件按原绝对路径投影进只读镜像，无宿主挂载。collector 的两个固定写入通过显式 I/O 适配保存到独立输出位置；不改读路径、计划或 trust。外部保全原输出字节，再放进另一个只读镜像供 Gate 独立复核。
6. **retire**：按原准备操作中的 seed/image/CID 身份进行有限清理并核对不存在。清理不能将失败/unknown 改成通过，也不能用新 ID 重试原未知操作。

bootstrap、helper 和逐任务 case 的资源边界分别登记，不能用此前 65 项测试的外层容器观察代替新 case 准入。当前动态 Linux capsule、Python 二进制 hash、派生 image、最终 plan/domain/trust 均未产生；manifest 保留 pending/null，不填伪造 pin。

## 原输入与路径

`candidate/inputs/historical/` 保留 9 份原字节，来自原 `quality-cli-20261204/run-y_colknh/C/positive`。独立 oracle 的 canonical 投影另存 `candidate/inputs/oracle.json`；对象与原 oracle 相同，预期输出摘要不从本轮实际输出生成。原 Darwin capsule 只用于追溯，不能冒充 Linux capsule。

这些是历史合成数据：`current_store_freshness=false`、`grants_authority=false`、`engineering_accepted=false`。原网站卷、Store、启动记录、提交记录和过期时间均未访问或更新。新 Linux capsule 只有在后续准确运行域实测后才能登记为观察结果。

prospective 外部 controller 位于固定 `linux-quality-recorder-domain-20261207` 根目录；产品 recorder 仍使用既有 `linux-quality-recorder-20261207/T` 固定根。当前文件仅在 `candidate/` 下准备，没有 promote 到实际执行路径。

## 运行与验收状态

本轮只有源码读取、AST 语法检查、字节/hash/Git 对应核查和非作者静态审查。准备的测试方法和真实 canary 均 NOT_RUN。是否允许下轮实际执行，必须由准确 package/input/domain 的独立预审记录及原工作包登记决定；本准备文档和配置文件不自行授权执行。

后续应先验证新控制器/接口的有限模拟反例，再按独立评审确定的准确边界执行 bootstrap 及真实链；任一动态输入变化必须重新绑定相关评审，不能绕过原窗口。Owner 不需要重复批准既有 OD-09 范围的研发。

## 后续限定验证：2026-12-07 03:15–03:16 UTC

上述准备之后，[20项接口测试](runtime/README.md)已由作者与非作者各实跑一次，均20/20通过。
它们仅验证模拟编排与固定文件写入路由；bootstrap、真实记录器/检查程序及完整验收仍未执行。
下一次固定bootstrap的准确运行意向已准备，仍须独立审查实际运行域，不能沿用20项结果自动放行。

## 后续准入阻断：2026-12-07 03:55 UTC脉冲

[bootstrap预执行审查](bootstrap-admission/README.md)发现固定helper与当前Docker不存在响应格式不兼容。
原bootstrap未运行，未安装或消耗原槽；该项blocked。下一项为明确调用点的窄源码修复与模拟字节反例，
既有20项GO保持原范围，不能据此放行不兼容的运行包。
