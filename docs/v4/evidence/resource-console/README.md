# WP-303：本地资源池快照前端

Owner 明确要求推进前端后交付的有限增量，未新增部署、模型会话、费用或权限。
实现及测试提交 `cbf9a9f41d9d7482b330dbf94f7064de62b52b9f`，页面实现首次提交
`8829b3798771fb8550e2ea65bfca3d2aa2571f97`。

入口：[apps/resource-console/index.html](../../../../apps/resource-console/index.html)，
[使用说明](../../../../apps/resource-console/README.md)。无构建依赖、外部字体或 CDN，
无需启动 HTTP 服务。初始空状态；演示须主动选择且明确标合成数据。支持导入既有
Store 原始状态/inspect 输出、Worker 搜索与状态筛选、资源详情、共享额度组、
工作包独立里程碑、证据引用及检查点恢复记录。

本版只读：不发送网络请求、不写浏览器持久存储、不改权威文件，不注册/启动/派单/
暂停/接管 Worker。缺失运行态显示未知；没有观测时间不拿导入时间替代；模型供应商
未提供时不把旧 Provider 引用推测成底层模型供应商。未知恢复时间不编造。

## 实测结果

- [最终 stdout](final/stdout.log) / [stderr](final/stderr.log)：**3 个 Python 测试通过**，
  0 失败/异常/跳过、退出 0。其中一个实际执行 **19 项 JavaScript 数据/交互检查**，
  不是另加 19 个 Python 用例；第二个核查静态资源、CSP 和 HTML 标识；第三个验证
  真正初始化的 Store 在共享额度事件前后的 JS 投影。
- JS 检查覆盖 N 供应商、共享组、未知状态与时间、非法输入/重复身份、只读不变性、
  未知 Adapter 能力搜索、凭证身份不输出、里程碑分离、空状态/演示/筛选/详情/导航、
  文本注入、错误导入保留原视图、2 MiB 上限、清除阻断迟到异步导入。
- 实际临时 Git/Store：3 个 Worker、2 个组；合成额度事件使共享组的 2 个 Worker
  受限，第三个保持 available。JS 读取真实 inspect JSON，运行前后状态文件字节相同。
  此项是控制器产生的真实文件 + 合成额度，不是供应商实际额度事件或真实机器注册。
- 每次执行 9 项 A01 隔离检查通过；最终 55 份源码输入与实现提交逐 blob 一致，
  原始/冻结输入运行前后不变。[SOURCE-BINDING.json](SOURCE-BINDING.json)。启动时
  HEAD 为页面初次实现提交，新增 Store 测试当时未提交；不能把通过记录归到旧 HEAD。
- **DOM 是确定性夹具，真实浏览器渲染、布局、键盘操作及实际文件选择器未测。**
  不能将这些 JS 检查或 CSS 媒体查询当成浏览器视觉验收。真实在线连接、页面执行
  控制、完整 Alpha 和非作者复跑也仍待验。

## 执行边界及未通过尝试

全部项目候选 JS/Python 和外部解释器源码编译均在原 A01 沙盒内；没有宿主候选
import。测试外壳沿用原 `profile()` 原字节规则，未增加网络/凭证/文件范围，
保持 600 秒总上限。[HARNESS-BOUNDARY.json](HARNESS-BOUNDARY.json)。

系统 JavaScriptCore 两次退出 −9，准确原因未确定；固定本机 Node 先因读取宿主
OpenSSL 配置被拒，改为无配置后在运行期初始化出现 allocator abort，未执行 JS
用例，根因不扩大推断。其前两次依赖冻结准备失败发生在候选启动前，无 result 文件。
以上记录均不记为通过。

最后使用 [QuickJS 官方源码](https://bellard.org/quickjs/) `2026-06-04`，下载归档
SHA256 `b376e839b322978313d929fd20663b11ba58b75df5a46c126dd19ea2fa70ad2a`。
源码冻结在 T、复制到 C 后编译，不安装到宿主，不作为前端产品依赖。第一次编译
因受限 uname/sysctl 和当前链接器断言失败；明确 Darwin 编译目标并使用同一系统
已有 classic linker 后在相同沙盒内成功，没有开放 sysctl 权限。
构建命令、日志与二进制指纹见 [RUNTIME.json](RUNTIME.json) 和 final 构建日志。

目录 jsc-default/jsc-no-jit/node-config/node-allocator/quickjs-linker 保留失败日志；
ui-initial 是增加实际 Store 集成前的 19 项 JS + 静态检查通过记录，最终结果只
计 final，不累加不同轮次。[SUMMARY.json](SUMMARY.json) 明确计数与未测项。
[FILE-MANIFEST.json](FILE-MANIFEST.json) 区分原件与路径脱敏后的哈希，原件在仓外。

本次没有重跑此前 180 项保全回归，也没有变更核心调度/协议/恢复代码。原保全
限定 GO 仍绑定 `30646eb865eae02ae4d2f13a4cb894a5166db45b`；新前端需单独复核。

## 后续评审

Advisor7251353967对本版本首次导入取消入口与畸形Worker状态提出REVISE。
原19项测试没有覆盖这两处反例；[新增反例及修复证据](../resource-console-fixes/README.md)
独立记录，保留本目录原始结果，不将后续修复追认到初版SHA。
