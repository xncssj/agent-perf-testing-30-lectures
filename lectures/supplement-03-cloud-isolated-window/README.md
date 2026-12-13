# 加餐 03 配套资料

本讲主题：云端隔离窗口与开压纪律精华：五步放行、熔断判断与资源对账？

本目录提供与正文同批次的云端隔离窗口速查卡，以及加餐 03 / 05 共用的阶段一真实模型基准脱敏教学包，供读者在没有云账号时完成预检判断、熔断停跑判定、回执与哈希核对、资源销项对账四项离线练习。本目录不包含正文图片与云端源码；案例源码与 k6 共享套件以 `case/` 下现行源码为准。

## 随课工程速查卡

| 参考 | 用途 |
|---|---|
| [加餐 03 云端隔离窗口速查卡](references/加餐03-云端隔离窗口速查卡.md) | 四机规格、Terraform 三层资源、`lab.sh` 十三命令与重建恢复顺序 |
| [云端脚本入口说明](references/cloud-scripts-entry.md) | 五个云端执行脚本的职责、输入输出、编排链路与公开边界 |

## 加餐 03 / 05 共用脱敏教学包

| 参考 | 用途 |
|---|---|
| [教学包说明](samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/README.md) | 文件清单、脱敏口径、三个离线判例与证据边界 |
| [离线四项作业单](samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/加餐03-离线四项作业单.md) | 预检、熔断停跑、回执哈希与资源销项四类练习 |
| [教学包离线校验脚本](samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/verify_teaching_pack.py) | 一键复跑正常、混轮与缺证三个判例 |
| [同轮窗口摘要](samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/window-summary.json) | 轮次身份、计量窗、指纹、门禁与限制声明 |
| [三态判定摘要](samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/run-sanitized.json) | 证据存在标记、覆盖时间戳与门禁读数 |
| [运行清单](samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/manifest-sanitized.json) | 阈值、脚本哈希与数据集指纹 |
| [k6 原始采样头](samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/samples-head-sanitized.ndjson) | 前 20 行采样，保留 `run_id` 标签 |
| [复核查询条件](samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/query-conditions.json) | Prometheus / Loki 查询模板与历史边界声明 |
| [教学回执](samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/teaching-receipt.json) | 文件字节数、SHA-256、源轮核验结果与已知缺口 |

## 相关公开案例代码

| 入口 | 用途 |
|---|---|
| [压测前检查清单](../10-plan-data-environment/references/pre-test-checklist.md) | 开窗逐项核对 |
| [三态门禁聚合与缺失证据拦截脚本](../../case/customer-service-ticket-system/testing/k6-suite/orchestrator/verify-run.py) | 运行摘要三态校验 |
| [证据包静态校验脚本](../../case/customer-service-ticket-system/testing/k6-suite/orchestrator/verify-evidence.py) | 证据包清单、哈希、样本与导航引用校验 |
| [非流式隔离压测编排入口脚本](../../case/customer-service-ticket-system/testing/k6-suite/orchestrator/run-isolated.sh) | 隔离压测编排入口 |
| [云端受控执行与结果回传入口说明](../25-minimum-tool-combination/references/lab-window-entry.md) | 云端生命周期管理职责与入口 |

## 使用方式与证据状态

1. 先读速查卡，按四机角色、三层资源与 `lab.sh` 命令边界核对开窗顺序；Docker 与 k6 套件相关准备见加餐 01、加餐 02。
2. 无云账号时，在教学包目录执行 `python verify_teaching_pack.py`，再依次跑 `--case mixed-run` 与 `--case missing-evidence`，对照退出码 `0`、`2`、`3` 理解 PASS、FAIL 与 NOT_VERIFIED 的区别。
3. 教学包只证门禁与包内哈希，不含全量逐笔判定文件，不支持逐笔重算合格率，也不推论容量上限；历史轮缺同窗 Loki 原始返回，跨源日志结论须登记为 `NOT_VERIFIED`。
4. 云端生命周期、证据收集、熔断控制与业务监控源码按发布进度逐步开放；本目录不重复存放 `case/` 下现行源码。
5. 正文与完整讲解请在专栏阅读。
