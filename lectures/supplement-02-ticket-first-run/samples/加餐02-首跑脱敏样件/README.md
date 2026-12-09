# 加餐 02 阶段一首跑脱敏样件与共用校验脚本

本目录随《Agent 性能测试实战 30 讲》加餐 02 提供，包含 6 份与正文读数同批次的脱敏证据样件（仅移除本机绝对路径并替换为 `<repo>/`，其余批次号、运行标识、工单号、耗时、词元估算、退出码与门禁原因码均原样保留）及 1 份非流式/SSE 共用的前置校验脚本。

> **行尾与哈希口径**：以下 7 份文件均以 **LF 行尾**保存，表中字节数与 SHA-256 均按 LF 字节计算。若在 Windows 环境经 Git 检出后转为 CRLF，核验哈希前请先执行 LF 归一（将 `\r\n` 替换为 `\n`）再复算。

## 文件清单

| 文件 | LF 字节数 | LF SHA-256（前 16 位） | 支撑正文位置与核验要点 |
|---|---:|---|---|
| `preflight_local.sh` | 2420 | `285e42c1b171fecd` | 非流式冒烟与 SSE 流式采集共用的前置停跑脚本（Bash）：清代理/网关/远程写入变量，显式退出校验 `provider=mock`、`model=mock`、`langfuse_enabled=false`、`java_service_enabled=false`、`stream_mode=real` 及工作树/Git 索引哈希（防 `PYTHONOPTIMIZE=1` 绕过） |
| `version-mock.json` | 4380 | `7888eaa6f2a7082d` | 版本指纹 `db1b40d7bf75dc13`、`provider=mock`、`model=mock`、`stream_mode=real`、`java_service_enabled=false`，以及 `file_hashes["test-data/tickets.json"]` 工作树原始哈希 `61824917de11044f...` |
| `smoke-jc02-smoke-local2-coordinator.ndjson` | 621 | `3f59f974825f44c6` | 隔离冒烟 `run_id=jc02-smoke-local2` 协调事件日志：第 4 行 `run_finished` 记录 `k6_exit_code="0"`，用于独立核验“退出码 0 仍判 `NOT_VERIFIED`” |
| `smoke-jc02-smoke-local2-run.json` | 1921 | `be25cb53a956f1c3` | 隔离冒烟三态封条：`status=COMPLETED`、`gate.verdict=NOT_VERIFIED`、`reason_codes=["MISSING_SAFETY_EVIDENCE"]`，`goodput_exclusion.missing_evidence` 标明缺失 `events/environment.ndjson` |
| `smoke-jc02-smoke-local2-summary.json` | 17319 | `01b99d0ab38544d8` | 冒烟原始摘要：2/2 合格、E2E P90 `3665.8ms`、`goodputScope="measured-window"`、`goodputDenomSec=7.301`、`goodput=0.2739`、`gitHead` 由编排器记录 |
| `stream_20261205_234837-client.json` | 15967 | `16e5dc1f58dd88b7` | SSE 3 笔流式采集客户端报告（`batch_id=stream_20261205_234837`）：`T00001` 主动断连（`client_aborted`，回退文本口径标 `flow_done=true/business_done=true/result_ok=false`，`total_tokens=null`），`T00002/T00003` 正常完结；聚合 3 笔、合格 2 笔、已知词元 5,179、覆盖率 66.67%、成本不可计算 |
| `stream_20261205_234837-server.log` | 4768 | `27942c07cab9ff89` | 与客户端报告同批次服务端日志：记录 `T00001` 的 `status=cancelled`、`stop_reason=client_disconnect`、`total_tokens=1220`（`usage_source=estimated`），以及同批 `T00002`（`run_id=83a5f764...`）与 `T00003`（`run_id=d509e9fd...`）的 `completed` 终态 |

## 建议核验顺序

1. **先核版本与数据身份**：打开 `version-mock.json`，确认 `provider=mock`、`model=mock`、`stream_mode=real`、`java_service_enabled=false`，以及 `test-data/tickets.json` 的工作树哈希 `61824917de11044f...`（在 Windows 检出下与 Git 索引 LF 哈希 `d0569de0ceb7222b` 仅差行尾符）。
2. **再核非流式冒烟“退出码 0 仍判未验证”**：依次核对 `smoke-jc02-smoke-local2-coordinator.ndjson`（`run_finished` 中 `k6_exit_code="0"`）、`smoke-jc02-smoke-local2-summary.json`（业务指标全绿、`goodputScope="measured-window"`、分母 `7.301s`）与 `smoke-jc02-smoke-local2-run.json`（`goodput_exclusion.missing_evidence` 标明缺 `events/environment.ndjson`，触发 `NOT_VERIFIED` 并被排除出安全约束后的合格 Goodput）。
3. **最后核 SSE 主动中断双端对照**：以 `batch_id=stream_20261205_234837` 和 `task_id=T00001/T00002/T00003` 为关联键，对照 `stream_20261205_234837-client.json` 与 `stream_20261205_234837-server.log`，验证“客户端无用量致成本不可计算，服务端日志留存 `client_disconnect` 与 1,220 估算词元，后续两笔正常完结”。

## 交接边界

- 本样件包仅用于加餐 02 本地首跑对账与核验练习；在公开仓库 `orchestrator/` 补齐 `lib.sh` 与双路监控脚本前，公开仓库读者可直接用本包完成三态门禁练习；
- 加餐 04 使用独立容器批次承接观测回查方法；
- 正式 RESAR 分析与真实模型性能结论继续引用第 13 讲归档。
