# 严格同源原台账修改准备验证（2026-12-08）

源码：`42fbf350d815c63af2adf3f0b4e46b7e87b95b5b`。

`framework/local/management_amendment.py` 是纯数据准备器，未激活宿主写入器。它只接受固定原任务 `wp303-console-attention`，要求提案版本、完整账本字节哈希与输入版本严格相同，重建完整提案并核对外供选择。旧快照提案配新HEAD会拒绝，不自动重基。

准备产物包括精确修改字节、diff、原任务前后值、原/新哈希和写入前条件。仅明确选中的新验收条目可以追加；必须原ready/in_progress，已验收任务不能凭追加标准继承accepted。目标贡献/责任文字只进入转义的待核对建议，原责任、状态、授权、期限、预算、其余31项和无关原文不变。超过256条的验收增补、来源/提案/选择篡改、重复标记和未知字段被拒绝。`prepared / not_written` 不表示已登记。

## 实际验证

作者与独立原槽各通过同样 **22项纯stdlib unittest**，共22个唯一方法，不是44项。本轮没有Node、浏览器或旧宽泛套件。

正向fixture采用实际P1独立浏览器下载的原提案，以及匹配的Git c301完整账本。固定历史检查时间为 `2026-12-08T09:43:00Z`；fixture review_ref是合成位置，未被当成真实评审证明。文件存于 `tests/console/fixtures/management-amendment/`，明确不是当前PMO或续期授权。`FIXTURE-REFERENCES.json` 记录原件hash及路径。

两轮实际39项预检通过，缓存隔离容器为network-none、无宿主挂载/端口/凭据、非root、只读根/输入、512MiB内存、64PID、1CPU。16个API guard与10个audit事件计数全0；原输入和临时目录不变、无子进程残留、原容器停止/删除及派生镜像删除有原始记录。独立核对80个原stdout/stderr哈希；公开选取测试attach原始输出，其他含宿主路径的运行journal保留在原私有证据中。没有候选宿主import或PMO写入。

- `SOURCE-MANIFEST.json`、`INPUT-MANIFEST.json`：准确源/文档/历史fixtures和8项执行输入。
- `source-review.json`、`execution-review.json`、`independent-result-review.json`：产品非作者审查、harness/controller交叉审查、实际两轮结果核验。
- `author.stdout.log`、`independent.stdout.log`：原测试输出，包含22项结果、39项边界观察和全部效果计数。
- `validation-harness.py`、`container-preflight.py`、`suite-contract.json`：准确测试原件，不构成宿主运行授权。
- `RESULT.json`、`FILE-MANIFEST.json`：限定结论与本目录hash；复制原件字节不变，未改写原证据。

## 限制与下一缺口

`proposal_sha256`/`selection_sha256` 明确是canonical JSON hash，与原下载rawbytes hash分开。`review_ref`只定位外部材料；external_review_verified与source_observation_verified均为false。CAS字段是待真实写者复核的条件，不是已实现的原子事务。readback_expectation只有预期绑定，实际commit/comment/readback字段为空，不能签发或伪造成功回执。

本次没有接通当前页面到登记，没有改当前完整账本，没有新宿主写入、GitHub发布、责任确认或工程验收。实际登记须沿原Lead锁/operation/publication记录完成独立review核对、当前HEAD与全文hash再核对、真实commit/Issue读回。原网站/原卷/窗口及旧失败/未知保留；完整管理闭环、真实CLI交付及Alpha仍未完成。
