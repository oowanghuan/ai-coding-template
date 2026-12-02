# 固定环境探针控制器：非作者执行前核查

本核查由`broker_independent`独立执行上下文完成，作者是`native_boundary`。本上下文
未修改受审控制器或Linux探针；先审查固定源码，再在作者明确冻结后新建T/C隔离
域运行fake Docker测试，并增加非作者反例。**没有实际调用Docker、下载镜像、创建
容器、改daemon配置、登录或调用真实供应商。**

**限定结论：最终准确源码的固定控制流程与A01 fake验收通过，可用于提交一次有限
无凭证环境探针的Owner批准请求。** 这不是环境批准、生产部署、真实Docker边界或
原生Worker准入。实际运行还须有Owner环境许可、准确源/二进制/镜像核对，以及
每个live观察门禁；任何unknown不转成pass。

## 准确对象

| 文件 | 最终SHA256 |
|---|---|
| host_preflight.py.txt | `38335333af5c200593e88bf3bfa04effd59bbf9d962c280ff14bdfb466d7d890` |
| probe.py.txt | `96cd8c89843c157c3456c4ada181da2561df996a6f9de281f4d34b4b4e583485` |
| test_host_preflight.py.txt | `e77fca808758b1d9a691d359c1a6f757a2f1815d19d4a6983520936a1d0aefd6` |

[launcher-proposal](../launcher-proposal.json)已同步上述对象、固定operation标签与
时间限制语义。仅该控制器的固定main入口可以考虑提升到既有私有证据目录；复用
其类或call方法拼装任意Docker参数不属于本预审范围。提案不是新PMO或调度器。
运行时文件未全部提交，[输入清单](final/input-check.json)以内容哈希绑定；记录中的
repository_head_at_run不是这些未提交输入的实现SHA。Lead提交后须另做blob核对。

## 独立发现与修正

初次冻结控制器`8072d8598be027d7713ddd98a032ca74a500da66e1e0570c1c2d1daefcb6d330`
的15个已有方法全过，但非作者6项中2项失败，见[修前日志](before/stderr.txt)：

1. attach返回0且给出完整成功JSON，但最终容器inspect的ExitCode=42时仍判pass。
   修后要求已保全停止观察中的ExitCode为严格整数0，CLI传输码不代替容器终态。
2. 没有证明daemon builtin seccomp，仅省略容器seccomp参数也被当作可通过环境。
   修后在pull/create之前固定读取Docker info SecurityOptions，只接受唯一
   `name=seccomp,profile=builtin`；缺失、自定义、未知、读取失败均阻断，不修改daemon。

静态预审另指出Popen之后选择器创建必须纳入finally覆盖，以及60秒仅是attach
观察上限。作者在第一冻结版本前已处理选择器异常并加固定子进程反例；最终文档
改为attach上限后有限停止/对账。没有把源码审查推成真实daemon或容器观察。

上述两项修订的中间ec4b版17方法+6独立反例通过，保留在[intermediate](intermediate/result.json)。
Root随后发现完整inspect可能记录未知对象Config.Env。最终3833版改为首次名称冲突
只读取ID；恢复/后续核对先取ID及两个任务标签，身份正确后才对准确ID取固定边界
投影。没有完整Config/HostConfig或Env/LogConfig，投影后再次核验身份。本上下文
重新冻结并增加两项独立检查，不把中间版本通过结论沿用到新代码。

## 独立实跑

最终运行UTC **2026-12-02 18:25:56.097248–18:25:57.245891**，见
[原始结果](final/result.json)，原始持久目录为
既有broker的`wp301-evidence/native-boundary-20261203/independent/run-shu27s0g/T/`。
复用原固定Seatbelt外壳，宿主只执行标准库冻结/记录；候选在无网络、无凭据的
冻结T/可写C内导入。Docker全部fake，真实子进程仅为沙盒内固定Python限时/输出探针。

- [18个已有方法](final/stderr.txt)通过，0失败/异常/跳过；包括超时、联合输出
  上限、选择器初始化异常收尾、未知create/start/remove、错误身份、未确认停止、
  seccomp/资源/输入漂移及不完整成功报告。
- [8项非作者反例](independent-probes.py.txt)通过：原6项包含准确镜像缺失只pull一次且
  先有意图；未知pull后不重发或create；cleanup返回另一ID不能误停/删除；create后
  冻结probe改变不start；容器非零退出不能pass；custom seccomp不因省略参数变builtin。
  新2项核验未知对象只取ID，以及对固定模板做合成值替换后JSON可解析且字段严格
  限定。后者只是静态拼接检查，不是实际Docker Go模板解析器实测；live解析失败
  必须阻断，不能回退完整inspect。
- 9项真实隔离canary通过；三个受测输入及冻结副本前后不变。真实Docker与供应商
  调用均0。已有方法与独立反例有覆盖重叠，不汇总为26个独立产品场景。

新投影探针初轮因非作者的合成fixture遗漏UsernsMode字段出现1异常，保留在
[fixture-error](fixture-error/result.json)；补合成字段后重跑，不改三个候选源字节。
修前输入和失败日志完整保留于[before](before/result.json)，最终结果见
[result](final/result.json)。公开日志只替换私有路径；raw日志指纹指私有原件，
不能据此核对脱敏副本。修前和最终两轮源码/冻结输入均未变化。

## 已核边界与必须保留的限制

固定main检查准确Docker二进制、同机socket和受审私有位置；专用空config/环境不
继承认证，不接受命令行自定义Docker参数。固定镜像digest、arm64、非root、无网络、
只读probe目录、限制CPU/内存/PID及有效inspect检查都在控制流内。固定源码复制后
还核对probe哈希；推广时必须从准确提交重新核对controller和probe字节，不能执行
正在编辑的仓内候选或把此审查扩到其他启动方式。

所有外部调用先保存意图；重进旧journal只进行外部只读对账，本地会追加观察。
未知create/pull不重发，未知start只能停止已核验的准确自有ID；任何ID/标签漂移或
停止不可确认均保留blocked，不根据名字删除冲突对象。保存inspect/日志后才对准确
已停止ID执行一次rm，未知remove不再重试；不prune、不删除共享镜像。

60秒限制attach观察，停止/inspect/清理各自另有有限时限；控制器崩溃或宿主退出时
不能保证容器绝对寿命≤60秒，也不能用CLI退出当容器停止证明。Linux probe成功最多
说明无凭证环境前提；builtin seccomp的live元数据尚未读取，真实namespace/bwrap、
认证隔离、工具闭包、全部原生写者停止、额度恢复和首任务交付仍未验收。

提交后，受测三源码已[逐blob绑定](../commit-binding.json)到
`b1830c1f336a478b7d085bb8b866d7ff1c964097`。公开独立探针展示副本仅去除末尾多余
空行；私有受测原件及其控制指纹原样保留，不改变三源码或实测结果。
