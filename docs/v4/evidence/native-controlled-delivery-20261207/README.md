# 原生结果消费、受控提交与 Ubuntu 服务探针

本轮推进同一 `wp303-native-first-delivery`。完成了原检查结果消费、停止对账接口、同一授权下更高 fencing token 的交接、受控提交和网页入口的连接；完整真实网站仍未交付。没有新增任务授权、供应商调用、Store 工程验收、费用、main 合入或发布。

| 范围 | 准确源码 | 作者 / 非作者实际结果 | 观察边界 |
|---|---|---|---|
| 原 checker 输出消费者及 capture 回归 | `47d76ecd0b1d887e04650f834d323ad96a127990` | 同一 33 项分别全部通过 | 自有 Git/Store/固定 Python fixture；checker 进程观察是替身 |
| 受控提交与可信网页会话接口 | `e5b61a335f346a70d0c7d9fd9b57212f60aaabc6` | 同一 96 项分别全部通过 | 实际自有 Git/Store/交接/提交；停止观察与 checker transport 为明确合成输入，HTTP 为替身 |
| 前端 completion 行为 | 同上 | 同一 62 项分别全部通过 | Node，6 项新增、56 项受影响回归；DOM/transport 替身，无真实浏览器 |
| 修正的 Ubuntu user-service 无模型探针 | `service/source/SOURCE-BINDING.json` | 一次实际运行，14 项检查通过并独立核对原证据 | 真实服务、cgroup、沙盒和子进程；没有真实编程任务或模型调用 |

96 项包含此前 33 项，不能相加计算新测试数量；双跑也不翻倍计数。三套隔离验证均零失败、错误、跳过，准确输入、缓存依赖和原身份清理分别保留。容器清理结论来自原 stopped 检查和移除响应，未另做 post-delete absence 观察。测试运行前发现的输入清单和选择标志接缝已修正，原未执行包和 REVISE 报告保留；没有把准备测试当作已运行。

## 产品变化

`NativeCheckResultReader` 逐项核对原八份输入、六个 case、原始输出和终止记录，不相信自报通过数量。`NativeCompletion` 用原 Bootstrap 的追加记录持久化每一步 intent、CAS 和结果，复用现有 `RecoveryController`、claim、handoff 与 submit，拒绝用新 ID 重做未知操作。新写仍要求原有效授权和原终止调用绑定；已完成的历史回执可只读重放。

`completion_ready` 只表示可请求核对和受控提交，保留 `reconciliation_required=true`；没有把 capture 或主进程退出当作全部写者已停止。页面始终只提交原 handle 与有限确认。可信 `NativeConsoleSession` 新增明确的 capture/completion 接线，没有新增浏览器配置入口或第二个 Store。

独立源码审查发现并修复了保存失败后内存领先于磁盘、同一控制器重新绑定清除失败标记的漏洞。实际用例覆盖原回执已提交但响应丢失、部分 handoff、授权过期、产物变化和禁止重复提交。结果的 `accepted=false` 保留；合成强停止观察不是真实执行域证明。

## Ubuntu 这次实际验证了什么

旧 `native-domain-canary-20261207` 在入组前失败、结果 unknown/false、槽位已用，原记录不变。新修正阶段在独立准确审查后，通过固定 transient user service 派生 supervisor 与 candidate，使二者位于同一委派树内；没有修改共享父权限、使用 sudo 或安装常驻服务。

实际观察到服务 generation、PID/startticks、cgroup inode、Delegate memory/pids、32 Tasks、512 MiB、50 秒 watchdog 与 5 秒 stop 设置。原子进程入组后，14 项沙盒检查通过；原 child 的 kill、wait、空组、删除及停止后写入标记稳定均有绑定证据。服务最终自然消失。

本次 `stop_requested=false`、`whole_unit_empty_observed=false`，未触发显式整单元 stop 或 watchdog 超时分支。原导出未包含两个 layout 原件，只能按已保留记录说明布局，不能补造缺失原始证据。`writer_stop_confirmed`、`execution_admitted`、`live_exec_equivalence_verified` 仍为 false。唯一修正窗口和槽位均已消耗，不续期或重试。

## 后续原任务

继续将这条有效服务方式接入真实 native console/launcher，明确版本与原服务 generation，保留旧 app.slice v1 语义；完成真实原始输入检查、全部写者停止证据、受控提交和实际浏览器旅程。首次部署还须以原安装回执及 Store ID 核对，BASE 的历史 absent_unverified 不能替代部署结果。#15、完整 Lite/S12/S15 和真实额度耗尽恢复仍未据此验收。

## 原始证据导航

- [33 项独立报告](reader/runtime/independent-final/REPORT.md)
- [96 项 Python 准入报告](completion/python-runtime/independent-review/r2/REPORT.md)；[实际独立结果](completion/python-runtime/independent-final/REPORT.md)
- [62 项 JS 准入报告](completion/js-runtime/independent-review/r2/REPORT.md)；[实际独立结果](completion/js-runtime/independent-final/REPORT.md)
- [修正服务源码](service/source/SOURCE-BINDING.json)、[准确运行前审查](service/runtime-review/REPORT.md)、[实际结果](service/actual/REPORT.md)
- [原件到公开件映射](PUBLIC-PROJECTION.json)、[公开文件清单](FILE-MANIFEST.json)

只做 literal 账户主目录和内网地址脱敏；原始私有记录不变。每组运行 raw 保留一份，服务只保留一份完整原始 envelope，未复制解码原件伪增证据数量。
