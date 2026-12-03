# 第 30 讲配套资料

本讲主题：运行三个月后，怎样制定从脚本到门禁和平台的演进路线？

本目录汇总本讲正文引用的现状对照与演进输入入口，对应正文中的现状四阶表、1—12 个月演进路线、四项维护机制、体系价值五率与停止加码条件。本目录不新增实验数据，案例读数以下方既有公开脱敏资产为准。

## 案例参考（公开脱敏版）

| 参考 | 用途 |
|---|---|
| [问题清单](../11-scenario-combination/references/issue-register.md) | 跨讲问题与缺口登记，对应未关闭的阻断与缺口项 |
| [取数与工具缺口清单](../25-minimum-tool-combination/references/tooling-gap-checklist.md) | 六件数据面能力与取数边界 |
| [真实模型轮次压测收尾阶段交接单](../13-execution-evidence/references/closeout-handoff-20261014v12real1.md) | 阶段一真实模型轮次七轮门禁与读数 |
| [三阶段全场景压测报告](../11-scenario-combination/references/three-stage-load-test-report-20260926.md) | 三阶段全场景压测结论 |
| [Langfuse 自托管说明](../26-evidence-chain-platform/references/langfuse-selfhost-readme.md) | 轨迹观测环境 |
| [Prometheus 监控说明](../26-evidence-chain-platform/references/prometheus-monitoring-readme.md) | 指标与日志观测环境 |
| [云窗入口说明](../25-minimum-tool-combination/references/lab-window-entry.md) | 云端压测管理脚本职责（不含内网脚本全文） |

## 相关案例代码

| 入口 | 用途 |
|---|---|
| [k6 套件说明](../../case/customer-service-ticket-system/testing/k6-suite/README.md) | 发压主链、日常复跑与门禁判定入口 |
| [本机隔离运行](../../case/customer-service-ticket-system/testing/k6-suite/orchestrator/run-isolated.sh) | 基准场景复跑入口 |
| [三态门禁校验](../../case/customer-service-ticket-system/testing/k6-suite/orchestrator/verify-run.py) | 运行摘要校验 |

## 使用方式与证据状态

1. 现状四阶与演进路线以正文方法为准，本目录只提供正文引用的证据入口，不重复正文讲解。
2. 阶段一真实模型轮次七轮通过、阶段二和阶段三的全时长稳定性补测为在库结论；生产环境容量、生产长周期与公网路径按不可推算处理。
3. 阶段三首字时延超标与知识库扩容性能骤降等仍开放的阻断与缺口项，以问题清单状态为准，未关闭前不写入放行结论。
4. 云端六条只读通道联调通过只代表数据源支持只读查询，凭运行标识自动取证尚未建成。
5. 云窗全量脚本含实验室内网地址，本仓库只发布职责说明；本机复跑以 `run-isolated.sh` 为准。

## 参考章节与使用说明

- 参考课程第 30 讲「性能测试目前处在哪个阶段？」「按月推进演进路线」「保证长期有效的四项机制」「怎么衡量体系有没有起作用？」「演进路线与停止加码条件」「推行时怎么避坑、破阻并进规划？」。
- 正文与完整讲解请在专栏阅读。
