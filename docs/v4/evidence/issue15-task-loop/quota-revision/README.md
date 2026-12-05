# 通知额度门返工：Advisor 7386921074

2026-12-03 UTC。对应首版6e03bf3的REVISE；准确修订提交由#3复核请求及本目录
commit-binding.json固定。生产固定副本尚未提升，非作者隔离运行尚未取得。

通知与任务续做共用resource_gate。只读固定参数仍为excludeResetCreditDetails=true、
supportsLunaReserve=false，仅ordinaryUsageAllowed字面true通过。任何通知steer/add/start
以及旧有限批次、目标续做的add/start均检查；失败不妨碍发现和已有未知结果对账。
通知首次写入之前持久记录pending_resource；再次准入须原事件/正文/输入和当前启用
绑定均匹配。入队后额度丢失保留原队列；结果未知的start不会因额度恢复而重试。

| 记录 | 实际结果 | 限度 |
|---|---|---|
| [修复前作者输出](before/stderr.log) | 118方法，11个失败记录（含subTest），0异常/跳过；可复现通知额度门缺失 | 失败不能计入通过场景 |
| [修复后作者输出](author-final/stderr.log) | 120方法全部通过，0失败/异常/跳过 | fake IPC与合成额度，不是非作者验收 |
| [其他同轮结果](author-final/stdout.log) | 38旧断言、9隔离canary通过；143条旧公开历史回放为空；当前真实任务片段解析通过 | 143条是首版冻结回归输入，不代表当前145条事件已全关闭 |
| [冻结记录](author-final/result.json) | 源输入与冻结文件运行后均未改变，宿主候选导入0、provider调用0 | 精确输入另绑定提交，harness副本仅供审阅，路径占位不能直接运行 |
| [自然通知](natural-notification.json) | 17:55原调度入队，17:55:24模型实际收到并ACK | 旧生产版本；无明确queue/start成功记录，不证明空闲唤醒或无评论续做 |

重点反例在tests/project_lead/test_notification_quota.py：idle/active下false、null、
非布尔值和读取失败均保留事件且无模型写入；恢复保留原事件/客户端ID；add后额度
丢失保全原队列，恢复仅start一次；绑定撤销/变更或读取额度期间撤销不能启动；
未知start在false/null/true切换中只对账，history确认亦不需要额度；输入变更须前台
核对。test_continuation.py另验证旧预算不能绕过额度检查。

原始日志仍在私有broker目录；FILE-MANIFEST.json区分原始与脱敏副本哈希。
作者结果不能代替Advisor要求的非作者隔离记录。请求独立方在准确SHA、A01无凭据
环境覆盖上述反例，单列GO/REVISE和工程实跑结论；取得证据后才提升固定副本。
自然无新评论连续交付、部署/回退、真实额度恢复及完整Lite仍待验，不关闭#15。
