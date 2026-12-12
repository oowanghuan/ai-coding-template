# WP-303 首任务草稿：非作者独立验收

核查上下文为`broker_independent`，实现作者为独立的`lite_journey`。本上下文没有
编写或修改受测实现；先只读核对，独立编写反例，在作者明确冻结后复制到新T/C
执行。作者修复后重新冻结，使用**同一组独立反例**复跑。没有改生产broker、绑定、
预算、工作账本或GitHub，没有在宿主导入候选，没有真实供应商调用。

**限定结论：已关闭本次独立发现的三项草稿边界缺陷，修正输入在此有限范围通过。**
本结论仅是既有Lite项目的三字段草稿入口工程检查，不是任务登记/授权/执行、真实
Worker、一次交付、S12完整旅程或Lite Alpha通过。

## 发现、修正与准确对象

初次冻结版的11项已有方法全部通过，但独立5项中有3项失败：

1. 源planned模板携带合法的implementer/reviewer/acceptor、外部效果及交付字段时，
   入口仍返回草稿；协议的planned校验没有保证这些字段全部为空。现在严格拒绝
   非初始授权/交付字段、非初始milestone及kind/state/risk策略漂移。
2. 初次读取后，install-journal的guide变更且原state/旧guide未变，入口未察觉。
   现在返回前比较完整安装journal，不把陈旧guide继续称为当前安装观察。
3. 新文件尚不存在，其原来缺失的父目录在读取期间变成普通文件，目标exists仍为
   false，旧版误接受。现在返回前重查父链，拒绝该变化。

初轮[原始失败的脱敏日志](before/stderr.log)及[准确输入](before/result.json)保留。
此轮`frozen_unchanged=true`，但`source_unchanged=false`：作者在得知缺陷后修改了
工作树，已经冻结的受测副本未变。没有把该例外擦除成整轮工作树不变。

最终三个候选输入：

| 文件 | SHA256 |
|---|---|
| framework/local/intake.py | `b2c724b3c7e91f19be39476ba0a85cc6dbd051ea5fb15ccd4ee80fc4f4729f17` |
| scripts/v4_lite_task.py | `3743bbea661bc21e78c87db060ee4459da200ee33e1891c665291666a6fe0cf1` |
| tests/worker_demo/test_lite_intake.py | `fd70e40ee96f71881b06bdec83386b3ac77653d77861cb73189dee6a213d1ca5` |

运行时尚未有包含三个候选文件的提交；`repository_head_at_run`仅是当时仓库HEAD，
不能当受测实现SHA。Lead随后提交实现`9ffdb181ebf84e7fd7bbb729eda301afa38de3d6`；
本独立上下文已将[65项输入清单](final/input-check.json)逐blob核对，全部匹配，见
[提交绑定](final/commit-binding.json)。后续任何修改不自动继承本结论。

## 独立执行结果

2026-12-02 **18:10:13.889402Z–18:10:51.651832Z**，新冻结运行目录位于既有broker
持久证据的`wp303-evidence/lite-journey-20261203/independent/run-d2nzoa66/`。
复用已审固定Seatbelt外壳，候选与真实Git/CLI只在无网络、无凭据T/C中运行。

- [14项已有方法](final/stderr.log)全部通过，0失败/异常/跳过。
- [同一5项非作者探针](independent-probes.py.txt)全部通过，0失败/异常/跳过。
  除三项修订，验证缺失父目录只观测、不创建，以及规则路径和symlink父链拒绝。
- 10项实际隔离canary通过。112个依赖逐文件匹配既有固定清单。
- 最终源码与冻结输入前后均不变；宿主候选导入0、真实供应商调用0。
- [实际三字段请求](final/request.json)、[独立CLI输出](final/stdout.json)和
  [交互记录](final/interaction.json)保存exit0、无Worker启动及未注册/未授权结果。
  确认次数0仅属于草稿准备步骤，不代表整个用户旅程。

14项与5项有意覆盖同一缺陷，不汇总成19个互不重叠产品验收场景；失败轮也不累计。
[最终result](final/result.json)记录原始日志指纹，公开日志只替换私有路径，不能用
原件指纹校验脱敏文本。

## 审查范围和保留限制

入口只产生符合现有协议的planned提案。实际Git基线、authority revision/指纹、
已安装guide及文件范围均从受测fixture取得；不在本V4仓库创建PMO状态。现有脏文件
使用实际内容哈希，新文件存在性单列；建议检查标为not_run，test_results为空。
扩展名不授予低风险或执行权，风险仍待确认。

状态文件字节/mtime保持，缺失互斥锁可能由既有Store.inspect创建，输出明确列在
operational_files_created，不再把“state未改”说成“所有项目文件绝不新增”。
symlink/hardlink/可执行文档和非法scope均拒绝。最终观察校验是草稿一致性检查，
不是跨文件原子执行租约；后续登记/授权/运行仍须按真实当前状态重新准入。
