# 加餐 03 / 05 共用脱敏教学包（20261014-v12-real1-b0）

本目录为《Agent 性能测试实战 30 讲》加餐 03 与加餐 05 共用的离线脱敏教学包，取材自已归档的阶段一真实模型基准轮 `20261014-v12-real1-b0`（原始归档已通过 `verify-evidence.py` 48 项核验与 `pt_handoff_check.py` 校验）。

## 目录清单

| 文件 | 用途 | 脱敏处理 |
|---|---|---|
| `window-summary.json` | 同轮窗口摘要（轮次身份、计量窗、指纹、门禁与限制声明） | 隐藏内部运行路径，保留全部门禁与口径字段 |
| `run-sanitized.json` | 三态判定摘要、监控摘要中的存在标记（`present`）与覆盖时间戳 | 控制机路径替换为 `<lab-artifact-root>` |
| `manifest-sanitized.json` | 当轮运行清单、阈值、脚本哈希与数据集指纹 | 隐藏内网/公网 IP、登录账号与机器路径 |
| `samples-head-sanitized.ndjson` | k6 原始采样头（前 20 行） | 隐藏内部路径与敏感地址，保留 `run_id` 标签 |
| `query-conditions.json` | 复核查询条件、Prometheus/Loki 查询模板与历史边界声明 | 明确标明历史轮缺同窗 Loki 原始返回 |
| `teaching-pack.sha256` | 上述 5 份数据文件的 SHA-256 清单（LF 归一口径） | 脱敏后重新计算 |
| `teaching-receipt.json` | 教学回执（字节数、哈希、源轮核验结果与已知缺口） | 供加餐 03 收窗对账与加餐 05 复核使用 |
| `verify_teaching_pack.py` | 一键离线复跑脚本，支持三个判例 | 纯只读脚本，不改写磁盘文件 |
| `加餐03-离线四项作业单.md` | 供无云账号读者练习预检、停跑、回执核对与资源销项的可填写作业单 | 区分真实归档摘要与教学判例模拟边界 |

## 离线复跑三个判例

在当前目录执行：

```bash
# 判例 1：证据齐备（预期 PASS，退出码 0）
python verify_teaching_pack.py

# 判例 2：混入其他轮次（预期 FAIL，退出码 2）
python verify_teaching_pack.py --case mixed-run

# 判例 3：缺少原始证据（预期 NOT_VERIFIED，退出码 3）
python verify_teaching_pack.py --case missing-evidence
```

## 证据边界（必读）

1. **只证门禁与包内哈希**：本教学包不含全量逐笔判定文件，不支持逐笔重算合格率，也不推论容量上限。
2. **`covers_measured` 仅证时间范围有交集**：`run-sanitized.json` 中 `environment.ndjson` 末条事件为 `12:11:11Z`、`business.ndjson` 为 `12:11:16Z`，均早于 `measured.end`（`12:11:19.205Z`），判定脚本只检查 `first_ts <= end and last_ts >= start`。
3. **历史轮缺同窗 Loki 原始返回**：本轮归档不含 Loki 原始返回，跨源日志结论应如实登记为 `NOT_VERIFIED`；Loki 实操演练请配合加餐 04 的本机端到端回查样例。
