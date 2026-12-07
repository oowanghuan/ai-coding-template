# 原 bootstrap 未准入：Docker 不存在响应不匹配

本轮**没有运行 bootstrap**，没有创建容器、安装外部控制器、注册激活配置或生成T输出。
准确原 helper `bb80f876…` 在独立预执行审查中被判定 **NOT_ADMITTED**；此前20项模拟
接口验证仍保持原限定GO，不能替代真实命令输出的兼容性检查。

## 实际发现

当前固定Docker CLI和缓存镜像的只读查询返回：

| 对象 | 退出码 | stdout | stderr完整行格式 |
|---|---|---|---|
| 原bootstrap helper/seed名称；此前已清理的原测试CID | 1 | `[]\n` | `error: no such object: <原名称或CID>\n` |
| 此前已清理的原派生镜像 | 1 | `[]\n` | `Error response from daemon: No such image: sha256:<原摘要>\n` |

原helper容器清理只接受 `Error: No such object: ...`，会将当前实际返回误判为清理未知。
原control的镜像清理还预期另一种前缀。helper镜像检查当前可匹配，但采用substring，需改为
完整精确行判断。记录器和回执consumer亦有同类容器消息假设。具体为[四文件七调用点](CALLSITES-READONLY.json)。

没有为制造“不存在”而删除资源或使用虚构ID。原bootstrap名称来自冻结helper；CID/镜像来自
此前已成功清理的author20原journal。6个查询均只读，12份stdout/stderr保全。
初始查询脚本在错误大小写断言处退出，前两次的退出码/逐调用时间未写入文件，因此在
[元数据](DAEMON-READONLY.json)中明确为null；没有事后补造。后续原名重复及原CID/镜像查询
有完整argv、时间、退出码和原字节。只读复核不是未知写效果重试。

## 保留的边界

原会话/HEAD为 `9d28462177961d72d65d0238ac98997fc7aa2e40`，247条完整评论未变。
固定外部control/helper、config/review、operation、bootstrap运行槽及PRODUCT T/C均未部署；
原helper与seed名称在daemon中不存在。缓存image及host Python/Docker字节与固定pins匹配。
这些检查没有覆盖上述已证不兼容，故未创建可激活control-review或control-input。

[拟安装清单](proposed-bb80/INSTALL-RUN-MANIFEST.json)冻结25个copy条目（含22个payload），
17个拟建目录、11个输出、固定命令及资源；状态保持NOT_ADMITTED。提案目录只是审查记录，
不是替换执行根或新attempt。原run/case/phase槽保持未用，prepare900s未开始。

[非作者阻断结论](independent-initial/REPORT.md)绑定准确原源码和只读证据。
不存在候选导入、Docker写效果、provider/SSH、安装拉取、权限变更、原网站卷访问或Store签认。
原未知/失败历史与全部回执字节保留。

## 下一有限修复

登记窄SOURCE后继：在后继包中修正helper/control清理，并同步既有recorder与回执consumer的
明确判断点；只接受已知完整消息行、退出码1、固定空stdout和准确原CID/image。
禁止strip/lower整段错误、模糊substring、额外行/错误ID/错误对象类型、权限或daemon错误被当成不存在。
原raw receipt不归一化重写，已有v1/v2原件仍可验证。准备纯模拟字节正反例并独立审源码，
随后才登记准确验证及新runtime pins；本次不偷偷替换原bb80运行。

当前bootstrap工作项blocked，修复项ready，Owner无需新增业务授权。03:55自然脉冲实际送达后
发现并保全此阻断；没有将ACK、路径不存在或源码GO记作成功运行。#15及完整Lite/S15仍开放。
