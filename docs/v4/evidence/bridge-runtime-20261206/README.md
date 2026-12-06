# 连接桥16项测试：实际运行与独立复跑

**16项全部通过，0失败；作者与非作者分别实际执行同一套16项，不能相加为32项覆盖。**

| 执行 | 结果 | 证据 |
|---|---|---|
| 作者 author-r2 | 16 passed / 0 failed；退出0；输入不变；容器清理确认 | [结果](author/RESULT.json)、[原stdout](author/stdout.log) |
| 非作者 independent_issue15 | 独立创建容器并复跑，同样16/0；退出0；输入不变；清理确认 | [独立报告](independent/REPORT.md)、[结果](independent/RESULT.json)、[原stdout](independent/stdout.log) |

Owner明确授权操作这些测试及安装必要JavaScript环境，记录于OD-12。本机原来已有Node22，
先前“没有JavaScript环境”的表述不准确；不可用的是原QuickJS入口及已失败的宿主执行边界。
本轮实际下载了[官方Node镜像](https://github.com/nodejs/docker-node/blob/main/README.md)，
冻结digest后在隔离容器运行，无需安装npm包或调用供应商。

- 产品与用例准确源码：`c9bd60ff6c4434661947240590db4d31d769af89`，三份JS原字节未改。
- 准确运行包：`70845f5e875a9ac2ad52d6fbc968c6040d9e03e3`。
- 实际运行器：Node.js `v22.23.5`，Linux ARM64。
- 镜像：`node@sha256:4e5e4d771c83a7427bf92fa7706b43a3bb0e0374ff2583319a4af2e46e05e694`。
- 冻结输入清单SHA256：`4a7d83deb5b5a8b6a82273e19258eac40c6bc7843e277793b47468764927c2fd`。

固定Node适配器补齐原QuickJS的load/print/quit入口，运行原桥接测试字节。默认失败，只有
16条PASS、唯一完整16/16/0汇总、所有预定文件加载且无异步异常时才成功，防止未决Promise
使进程静默退出0。VM用于兼容，隔离由经独立审查及实际核对的容器承担。

## 实际执行边界

固定本机Docker socket、二进制指纹、空CLI配置和干净宿主CLI环境；镜像按digest启动，
不继承任意DOCKER_HOST或凭据。容器为65534非root，cap-drop ALL、no-new-privileges、
network none、只读根和固定输入，只有临时/tmp可写；1CPU/256MiB/pids64，外层45秒截止。
未挂载仓库、HOME、Docker socket或凭据。两次成功执行前各有39项观察通过，之后才加载测试。
检查真实PID/环境、只读写拒绝、接口和路由；固定literal连接返回ENETUNREACH。
这39项是执行前检查，不与16项产品逻辑用例混算。

## 保留的失败与修订

1. 原准确M5单次marker诊断实际失败：缩小process规则后，仍可读到同一自有目标的公开标记。
   其他九项为true不能覆盖该失败；两个自有进程均已清理。[原结果](failures/m5/result.json)、
   [独立核对](failures/m5/independent-review.json)。不解除原M5/B1/native阻塞。
2. 第一轮容器在产品加载前停止：/proc列出默认隧道设备，原“只能有lo名称”判断失败，
   测试执行0。[失败结果](failures/container-r1/RESULT.json)、[原stdout](failures/container-r1/stdout.log)。
   确认该容器停止并删除后，才修订检查与输入版本：只接受本次实际观察到的九个隧道名、
   全部计数为0、IPv4/IPv6无非lo路由，并保留socket仅lo及实际无路由连接。旧记录未覆盖。
3. 独立审查要求固定Docker endpoint及清空继承环境，修订后才开始运行。所有原意图、
   CLI日志及SHA均在既有私有证据目录保全；公开RESULT是明确的投影，不冒充完整原journal。

## 范围限制

这些用例实际运行了产品JS，但fetch、定时器和AbortController是确定性模拟。没有运行真实
浏览器、真实HTTP、真实120秒等待、原Python/QuickJS包装入口或宿主Darwin runner。
不据此声称完整前端流程、两个真实CLI、额度恢复或Lite/S15已通过。

安装镜像保留供后续准确验证；本次三个测试容器均已清理。没有生产部署、额外费用、main
合入或发布。文件指纹见[总清单](FILE-MANIFEST.json)，运行时版本见[环境记录](environment.json)。
