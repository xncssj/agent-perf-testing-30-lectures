# 加餐 02 配套资料

本讲主题：客服工单案例首跑精华：本地环境、数据指纹、非流式冒烟与 SSE 流式采集？

本目录提供与正文读数同批次的阶段一本地首跑脱敏样件与共用前置校验脚本，供读者在本机拉起阶段一服务后，对照核对数据指纹、非流式冒烟三态门禁与 SSE 流式双端证据。本目录不包含正文图片，三阶段案例源码、k6 共享套件与合成测试数据以 `case/` 下现行源码为准。

## 随课首跑脱敏样件

| 参考 | 用途 |
|---|---|
| [样件包说明](samples/加餐02-首跑脱敏样件/README.md) | 文件清单、LF 行尾与 SHA-256 口径、建议核验顺序与交接边界 |
| [本地环境与数据指纹共用前置校验脚本](samples/加餐02-首跑脱敏样件/preflight_local.sh) | 非流式冒烟与 SSE 流式采集共用的停跑校验（Bash） |
| [版本指纹样件](samples/加餐02-首跑脱敏样件/version-mock.json) | `provider=mock`、`model=mock`、`stream_mode=real` 与工单工作树哈希 |
| [隔离冒烟协调事件](samples/加餐02-首跑脱敏样件/smoke-jc02-smoke-local2-coordinator.ndjson) | `k6_exit_code="0"` 的协调事件记录 |
| [隔离冒烟三态封条](samples/加餐02-首跑脱敏样件/smoke-jc02-smoke-local2-run.json) | `NOT_VERIFIED` 与缺失 `events/environment.ndjson` 的原因码 |
| [隔离冒烟原始摘要](samples/加餐02-首跑脱敏样件/smoke-jc02-smoke-local2-summary.json) | 2/2 合格、E2E P90 与 Goodput 分母口径 |
| [SSE 流式客户端报告](samples/加餐02-首跑脱敏样件/stream_20261205_234837-client.json) | 3 笔流式采集、主动断连与用量缺失单列 |
| [SSE 流式服务端日志](samples/加餐02-首跑脱敏样件/stream_20261205_234837-server.log) | 同批次取消事件、`client_disconnect` 与估算词元 |

## 相关案例代码

| 入口 | 用途 |
|---|---|
| [本地 SQLite 临时测试库初始化脚本](../../case/customer-service-ticket-system/app/single-agent/scripts/init_db.py) | 初始化本地临时库 |
| [245 条共享基准工单数据集](../../case/customer-service-ticket-system/testing/test-data/tickets.json) | 基准工单数据 |
| [基准工单数据清单与字段字典](../../case/customer-service-ticket-system/testing/test-data/MANIFEST.md) | 版本号与工单条数登记 |
| [按随机种子幂等生成工单数据脚本](../../case/customer-service-ticket-system/testing/test-data/generate.py) | 固定种子生成基准数据 |
| [Python 离线业务判定自测脚本](../../case/customer-service-ticket-system/app/single-agent/tests/performance/selfcheck.py) | 业务判定离线自测 |
| [k6 套件离线断言自测脚本](../../case/customer-service-ticket-system/testing/k6-suite/selfcheck.mjs) | 判定逻辑离线自测 |
| [四级业务判定与降级规则核心源码](../../case/customer-service-ticket-system/testing/k6-suite/lib/judge.js) | 逐笔业务判定 |
| [压测指标与门禁核心契约定义](../../case/customer-service-ticket-system/testing/k6-suite/lib/contract.js) | 指标与门禁契约 |
| [非流式隔离压测编排入口脚本](../../case/customer-service-ticket-system/testing/k6-suite/orchestrator/run-isolated.sh) | 隔离压测入口 |
| [三态门禁聚合与缺失证据拦截脚本](../../case/customer-service-ticket-system/testing/k6-suite/orchestrator/verify-run.py) | 三态门禁聚合 |
| [SSE 流式性能采集与主动断连脚本](../../case/customer-service-ticket-system/app/single-agent/tests/performance/stream_benchmark.py) | 流式采集与主动断连 |
| [单智能体业务判定公共函数源码](../../case/customer-service-ticket-system/app/single-agent/tests/performance/common.py) | 业务判定公共函数 |
| [近似中文分词与 Token 边界计算源码](../../case/customer-service-ticket-system/app/harness/tokenization.py) | Token 边界计算 |
| [三阶段共享判定主链适配器源码](../../case/customer-service-ticket-system/testing/k6-suite/stages/base.js) | 跨阶段共享判定 |

## 使用方式与证据状态

1. 先按正文第一节拉起阶段一本地模拟服务并核准 `tickets.json` 三方哈希，再执行 `preflight_local.sh` 完成前置校验。
2. 非流式冒烟在公开仓库 `orchestrator/` 补齐 `lib.sh` 与双路监控脚本前，可直接用随课样件完成三态门禁核验练习。
3. 样件均以 LF 行尾保存，README 登记的字节数与 SHA-256 按 LF 字节计算；Windows 检出后核验前需先做 LF 归一。
4. 样件为 2026-12-05 本机实跑同批次原件，仅用于本地首跑对账与核验练习，不用于容量与真实模型性能结论。
5. 正文与完整讲解请在专栏阅读。
