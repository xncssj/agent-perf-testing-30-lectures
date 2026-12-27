# 加餐 05 配套资料

本讲主题：只读观测复核与 AI 辅助协作精华：离线复核、Prometheus、Loki 实操与人工放行。

本目录提供随课只读复核与 MCP 边界速查卡、云端双通道 SSH 隧道入口说明，并与加餐 03 的共用脱敏教学包、加餐 04 的本地端到端回查样例衔接。可公开的校验源码与只读工具说明按下方入口阅读；云端部署脚本、私网地址与原始归档证据不随公开仓库发布。

## 一、随课速查卡与入口说明

| 素材 | 用途 |
|---|---|
| [加餐 05 只读复核与 MCP 边界速查卡](references/加餐05-只读复核与MCP边界速查卡.md) | 离线复核命令与退出码、十件入库文件明细、六件只读 MCP 强制层、交接对抗校验与人工闸门 |
| [云端双通道 SSH 隧道入口说明](references/cloud-tunnel-entry.md) | `tunnel.sh` 的 `obs` / `mysql` 双通道职责、端口映射与公开边界 |

## 二、离线教学包与回查样例

| 素材 | 位置 |
|---|---|
| 共用脱敏教学包说明 | [加餐 03 / 05 共用脱敏教学包](../supplement-03-cloud-isolated-window/samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/README.md) |
| 教学包离线校验脚本 | [三案例离线复跑与哈希校验脚本](../supplement-03-cloud-isolated-window/samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/verify_teaching_pack.py) |
| 同轮窗口摘要 | [阶段一真实模型基准窗口摘要](../supplement-03-cloud-isolated-window/samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/window-summary.json) |
| 脱敏运行门禁摘要 | [阶段一真实模型基准脱敏门禁与证据摘要](../supplement-03-cloud-isolated-window/samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/run-sanitized.json) |
| 本机 Loki 回查样例 | [本地容器化单笔跨源回查脱敏样例](../supplement-04-observability-trace-setup/samples/加餐04-本地端到端回查样例-20261205.json) |

## 三、核心校验与只读工具源码

| 素材 | 位置 |
|---|---|
| 三态门禁聚合校验源码 | [三态门禁判定与覆盖边界校验脚本](../../case/customer-service-ticket-system/testing/k6-suite/orchestrator/verify-run.py) |
| 证据包封装源码 | [入库证据包最小可复核集合封装脚本](../../case/customer-service-ticket-system/testing/k6-suite/orchestrator/package-evidence.py) |
| 证据包静态校验源码 | [云端归档证据包完整性校验脚本](../../case/customer-service-ticket-system/testing/k6-suite/orchestrator/verify-evidence.py) |
| 交接包对抗校验源码 | [多智能体交接包静态校验与防绕过脚本](../../case/customer-service-ticket-system/testing/performance-test/tools/pt_handoff_check.py) |
| k6 套件自检源码 | [k6 压测套件静态自检与断言脚本](../../case/customer-service-ticket-system/testing/k6-suite/selfcheck.mjs) |
| 业务判定契约 | [k6 业务判定契约与阈值配置](../../case/customer-service-ticket-system/testing/k6-suite/lib/contract.js) |
| 业务判定实现 | [k6 业务判定与指标计算脚本](../../case/customer-service-ticket-system/testing/k6-suite/lib/judge.js) |
| 只读工具层与边界 | [只读 MCP 工具层与操作审批矩阵](../../case/customer-service-ticket-system/ops/tools/ops-mcp/README.md) |
| Loki 只读封装源码 | [Loki 只读查询服务封装](../../case/customer-service-ticket-system/ops/tools/ops-mcp/loki-readonly/server.py) |
| 云端受控入口 | [云端受控执行与结果回传入口说明](../25-minimum-tool-combination/references/lab-window-entry.md) |
| 测试数据清单 | [案例测试数据与版本清单](../../case/customer-service-ticket-system/testing/test-data/MANIFEST.md) |
| 窗口包原件 | [阶段一真实模型基准归档窗口包](../../case/customer-service-ticket-system/testing/performance-test/reports/窗口包-20261014-v12-real1-b0.json) |
| 证据包导航 | [阶段一真实模型基准证据包导航](../../case/customer-service-ticket-system/testing/evidence/124031-20261014-v12-real1-b0/NAVIGATION.md) |

## 四、使用方式与证据边界

- 先跑加餐 03 共用脱敏教学包的三案例离线复核，确认退出码 `0`、`2`、`3` 与 PASS、FAIL、NOT_VERIFIED 的对应关系；Loki 回查演练复用加餐 04 的本地端到端回查样例。
- 只读 MCP 工具的强制层在数据库账号、服务端白名单、代理策略与 RAM 权限，不在工具描述的自报字段；`evidence-readonly` 与 `lab-ops` 仍为设计占位，不可启用。
- `pt_handoff_check.py` 与 `verify-evidence.py` 是静态与结构校验：证明交接包或证据包自洽，不证明业务合格、模型质量或性能达标。
- 云端内网地址、SSH 凭据与完整部署脚本不随公开仓库发布；窗口包与证据包导航只作字段与引用关系示例，完整逐笔归档仅在本地案例仓库留存。
