# Ubuntu Worker 接入助手：盘点与安装计划

范围：`wp303-worker-setup-preflight-source`，继承OD-09/10/11与工作包§16.70。
本次由Advisor通知触发前台对账后认领；不声称无新评论自动开工。

准确实现`47da35c9dfe0751b5789b435dbd2a78f25767e51`已获非作者
[SOURCE GO](independent/REPORT.md)，[输入和19项预备测试](independent/review.json)
逐项固定；实际测试0、候选导入0。首版`921cced`的REVISE保留：缺失dpkg数据库
被误报为包缺失，修订为unknown/source_missing并新增反例。不得把静态检查算测试通过。

## 交付范围

实现位置为`framework/local/node_setup.py`、`scripts/v4_worker_setup.py`、
`tests/onboarding/test_node_setup.py`。目标是用户无需手工编写JSON，即可查看固定系统/
工具观察及准确版本的确定性安装计划。计划不执行安装，也不授予任务或项目写权限。

盘点只观察固定有限来源，不执行PATH发现的二进制，不读取认证/config/环境内容。
缺失、未知、冲突分别保留；原观察、原operation、计划指纹与恢复语义不能因重试改变。
不扩张`project-plan/1`写入范围，不创建第二个Store或PMO账本。

接口示例（已写源码，本项未执行）：

```sh
python3 scripts/v4_worker_setup.py collect
python3 scripts/v4_worker_setup.py plan --cli codex --version 0.174.0
```

默认输出可读检查结果，`--json`用于后续受信调用。未指定版本或缺准确目录记录时
明确blocked；已有CLI只记present_unverified并保留，不执行它查询版本。常见
`python3`符号链接亦待核对版本/入口关联，不能报告缺包并要求重装。
原operation在这里是确定性提案标识；纯reconcile不保存意图、自动发现旧操作或生成
持久安装回执。未来受信调用方须复用原记录机制，不能把重跑plan当未知效果恢复。

安装、认证、登记与执行准入是不同观察。Linux原生CLI的限定现场样例不证明现有
Darwin Runner已支持Ubuntu，亦不能作为该新工具的运行验收。源码准确审查与本工具
实际运行分列；本有限源码项所有行为测试保留NOT_RUN。

## 与真实工作和轮询恢复的关系

[恢复审计](recovery/REPORT.md)解释为何原ready项未获自然认领：两条已处理意见
的公开回执格式没有被安装消费者接受。规范回执已补齐，原评论与ACK未重写；完整
210条回读后，安装消费者纯解析pending=0，原配置仅更新Owner已读指纹。
这是前台修复结果；随后自然运行的观察另列，不能把手动解析当作自然续做。
20:55原自然轮次已实证pending=0、任务可见；当前会话忙而deferred且无queue writes，
见[原结果投影](recovery/natural-recovery-2055.json)。未证明本项idle自动启动或交付。

[Ubuntu开发基线](../ubuntu-worker-setup-20261207/DEVELOPMENT_BASELINE.md)记录此前
Owner直接要求的安装、登录、单任务和双任务测试。其源码、运行域和结论与本工具分开；
原双任务批次产物位置失败保持。原始资料保存在既有私有broker证据目录，公开材料
仅为脱敏结果与独立报告，不含地址/账户/凭据。

完整一站式接入还需要实际安装/恢复执行、官方登录检查、原Store注册、Linux执行
适配及首任务独立验收。本次不得宣称Worker可调度、完整前端流程或Lite/S15完成。
