# 固定合成项目启动组合：SOURCE ONLY

准确源码：`10180918d84210f852cc7659fe0028ba6ae445d6`；基线 `bffe26c3528224eba4f1cffc17a5a8e7cd845957`。
作者 native_readiness（产品组合）、wp302_recovery（准备测试）、root（浏览器阶段/说明）；
非作者 independent_issue15 的准确审查见 [REPORT](independent/REPORT.md)。所有行为均 NOT_RUN。

## 实际交付

原 `open_console_server` 只有库接口。本次 `open_fixture_console` 实际组合固定资源、
已有 Lite Store 的项目/worker/session身份、ConsoleBootstrap 与该 server；没有初始化
第二 Store、注册新模型会话或供应商。显式边界寿命依赖缺失时，在任何资源/Store/绑定前拒绝。
传入 context 对象只是可信调用契约，不证明隔离；完整候选须在导入/调用前已独立准入。

默认执行禁用。可信构造参数固定文档/内容/身份及调用依赖；invoke须是既有
execute_fixture_operation 的已审隔离适配，没有默认宿主回退。用户页面仍只输入任务意图、
原handle及有限确认，不能传actor、宿主路径、命令、输出内容或验收pins。

实际调用顺序为：原资源读取 → 既有Store身份检查 → bootstrap持锁 → server绑定。
退出先等当前同步请求结束，再关闭server、释放bootstrap、退出边界；失败保全原证据。
边界 __exit__ 的真值不能吞掉未知操作异常。请求停止仅阻止后续accept；deadline不能
中断正在执行的调用，也不能证明所有执行域写者停止。独立调用边界仍负责真实超时/停机。

一次性fragment URL仅交可信调用方，不日志/公开/持久化；不自动打开浏览器或创建线程。
原授权必须显式提供，浏览器确认后再由可信方绑定固定执行入口，恢复不自动批准或启用。
原unknown与原operation/CAS沿既有输入链保留，不清除、不换ID重试、不fresh覆盖历史。
已有capture_delivery和provide_quality_observation通过可信入口转发原请求/字节/指纹，
不运行collector/Gate、不造oracle/签名/accepted。内存质量观察恢复后须重新核对和提供。

## 已准备、未执行

19 个源码测试，分完全fake生命周期组和原Git/Store/bootstrap配fake server/
boundary的恢复组。两组均未导入或执行；mock不是网络/隔离/实际运行证据。
三段真实浏览器helper覆盖表单登记、使用已提供的原批准、明确执行固定任务并读取导出；
复用上一批原生首绑helper，不拦截fetch或伪造Origin，不自动构造grant。
第三阶段未来经页面明确请求真实synthetic runner，并非无执行模拟。
helpers要求未来已准入的browser/server harness；当前没有运行它们或建立这个环境。

静态审查发现测试FakeBootstrap原registration字段不足，以及浏览器refresh应等status而非
describe；均在源码修正。DOM断言等待busy结束并核对正向结果，避免把暂时disabled当成功。
具体输入/历史轨迹见独立报告，未将静态发现称为实测失败或行为关闭。

## 当前边界和下一步

本限定启动组合源码没有尚未关闭的阻断发现；这不等于整个仓库再无安全源码工作。
现有具体剩余为：准确环境/launcher准入、真实browser/runner harness的运行与取证、
原两CLI首任务和独立质量验收、全写者停止及未知效果对账、#15自然idle/额度恢复/S15。
沿原四个blocked记录责任/最小解除动作；不为获取脉冲新增占位后继，也不宣称产品完成。
B2精确单次诊断仍待原请批回复，未执行；原一次B1已用完且失败，诊断成功不自动准入。

完整读取#3原187条并核对与上一检查点一致，原任务脉冲7db01c6实际ACK已保全。
原queued/no turn_id/no start_intent只能证明任务选中与模型实际收件，不能证明idle启动；
自然观察详见独立证据。未手工kick调度、重置预算或替换会话/历史ACK。
15:00 UTC+7为后续公开复核点；18:00完整可操作前端仍有实质延期风险，无运行URL。

15:00是计划复核节点，不是已建立的自动唤醒保证：线上目标对账候选尚未提升，零Ready
时原安装版不能据此声明会自动启动模型。本轮没有为实现这一承诺新造调度或假任务。
