# Ubuntu 首节点就绪记录（部分就绪）

按[原模板](../../templates/NODE_READINESS.md)记录；本单是现场证据，不是新的任务权威。
日期：2026-12-07 UTC+7；实际远端观察2026-12-06 17:57:53 UTC。节点别名ubuntu-worker-01，
现场Owner提供SSH连接用于盘点；PL完成两次只读连接。地址及用户名仅留原私有证据目录，
密码不保存。SSH首次记录主机指纹，独立核验尚unknown，不据此宣称受信节点已绑定。

| 项目 | 观察 | 状态/限制 |
|---|---|---|
| 系统 | 自报Ubuntu26.04.1 LTS、x86_64 | 已读元数据；兼容性未验 |
| 资源 | 4逻辑CPU、7223MiB内存、根分区89977776KiB可用 | 单次快照，不是持续资源保证 |
| Git/Python | Git2.53.0、解释器Python3.14.4；python3元包3.14.3-0ubuntu2 | 两种版本分别保留；依赖兼容未验 |
| 其他CLI | 当前PATH未发现node/docker/codex/claude | 不能推断整机任何位置均未安装 |
| 执行边界元数据 | cgroup控制器可见、userns_clone=1、AppArmor限制userns=1、AppArmor=Y | 仅配置观察；未创建namespace/容器或运行隔离探针，不能据此准入 |
| 模型认证/额度 | 未检查 | unknown，不读凭据 |
| 工具包/服务 | 未安装、未启动 | not_run，无sudo、无配置/权限修改 |
| Worker注册/首任务/验收 | 未执行 | not_run；旧Darwin runner不能直接在Linux使用 |

[结构化观察](readonly-observation.json)保留事实与限制。私有原始记录位于既有broker的
wp303-evidence/ubuntu-worker-setup-20261207，未迁移旧会话或认证。无现存研发成果搬迁，
未把机器安装视为项目写权切换。下一产物是接入助手的有界盘点/计划源码；之后才是准确
安装实现、Linux执行域、有效登录和真实首任务。真实业务/生产权限及新服务不由本单授予。
