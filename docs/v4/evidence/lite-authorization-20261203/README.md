# WP-303：准确文档任务的显式有限授权

Advisor[7363461331](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7363461331)
已对完整受审`aa55df952d9f932937ca335ac57e45ca6a730361`给限定建议GO，仅覆盖本组件。
Advisor只读核对，非作者实跑与其结论分开；后续文档HEAD不改变评审对象，也不授予
部署、真实执行或自动续做权限。

Owner本次要求继续前台工作，沿既有OD-09补已登记planned任务与原执行权检查之间的
缺口。作者为authorization_path，独立工程核查为authorization_acceptance，Project
Lead负责集成、静态复核及原Store并发回归。产品实现与Project Lead自动激活预算无关，
没有修改生产broker、续期预算或调用真实供应商。

## 行为与边界

原Store.change / v4_local.py新增authorize-document-task，复用原operation、短锁
快照、锁外文件工作、revision+完整状态指纹CAS和原子提交，不创建另一份状态库。
原登记operation的action/status/actor/intent/result必须绑定原完整draft，当前完整WP
必须仍与该初始登记相同，且匹配调用者确认的WP指纹/revision。不能把任意planned
任务、改过的范围或已运行任务借此入口重新授权。

仅受信Owner controller可明确提供decision_ref、已登记且排序唯一的environment_refs、
confirmed_risk=medium和expires_at。期限必须在当前时刻之后且不超过24小时，提交
前按实际时间重新核对。授权只包含该WP、原role、准确原paths、指定hosts，无外部
副作用。仅移除原草稿“风险/授权未确认”这一准确阻塞；保持medium、原milestones、
planned状态，不降低风险、不创建Assignment或启动Worker、不改其他任务/预算。

项目暂停或budget不是available则拒绝。bootstrap默认仍为unknown，本测试的
available预算/初始host是明确的合成前置配置，不是已实现真实项目预算确认流程。
actor和decision_ref是受信controller传入的标识，不是OS身份认证或外部批准证明。
不同现存Owner可确认另一现存Owner登记的任务，原登记intent仍按原actor核对。

锁外检查当前Git HEAD/index、文档内容/父链/单链接、guide和安装journal；两次检查
间journal也必须一致。重叠unknown执行域拒绝，独立范围unknown保持。文件核验是
观察，不是seal；真正执行时仍须重新检查输入和准确launcher。新动作跳过_expire，
避免授权顺带清理其他租约。末次CAS拒绝同revision的状态替换或并发提交。

原operation/intent重放优先返回历史回执，不再次检查已删除的文档，不创建第二grant，
也不恢复已撤销/暂停的权限。结果current_execution_admission=not_checked明确表示
尚未检查当前执行准入；原claim/start仍受当前授权/预算/环境/资源门禁控制。

## 实际验证

| 轮次 | 结果 | 解释 |
|---|---|---|
| [缺入口红轮](red/stderr.log) | 16方法，1失败/38异常子记录，exit1 | 原代码无此入口；保留原失败，不算最终回归 |
| [首版](initial/stderr.log) | 16方法，15通过/1 fixture异常 | 过期用例mock时间被inspect提前消费；修正测试调用后重跑 |
| [作者最终](final/stderr.log) | 73方法，70通过/3跳过，exit0 | 新授权17、原登记16、草稿14、Store26；新增17全部通过 |
| [共享Store并发](concurrency/stderr.log) | 23方法全部通过，exit0 | 原claim/dispatch/restore慢路径、prepared恢复竞争与撤权回归 |
| [非作者独立验收](independent/README.md) | 同73方法70通过/3跳过，另6反例全过，exit0 | 全新T/C；撤销后重放、真实重入竞争、文件变更与unknown范围保全 |

3项跳过来自原嵌套Seatbelt限制，未当通过；各轮独立统计，不叠加为产品覆盖率。
作者用真实隔离Git/Store及CLI验证登记→授权→原register-worker/claim，未实际启动
provider。负例覆盖额外授权字段、伪造登记回执/任务、暂停/未知预算、重复/丢失回执、
文件变更、安装记录变化、同revision并发修改、锁外核验期间到期。

作者和并发组各10项A01检查通过，69源码输入、112既有冻结依赖一致。新T只读、C
单独可写，保护路径/网络/其他进程信息被拒绝；宿主仅标准库编排，没有导入候选。
原件位于原broker持久目录wp303-evidence/lite-authorization-20261203，公开副本仅
替换私有路径；日志SHA256对应私有原件。运行时HEAD不是受测候选提交，另用逐blob
commit-binding绑定实际实现。失败轮次、原harness和依赖清单均保留。

实现提交`07fe5c55cf2a0372559eb4ccdf6efb0387d5729d`；非作者结果见
[independent](independent/README.md)，与作者及并发组同版输入分别核对。
这次只交付显式文档授权组件；低风险完整S12、真实CLI启动边界、额度停机/恢复、
全部写者停止/未知外部效果、跨机器接管及Lite Alpha独立整体验收仍未完成。
