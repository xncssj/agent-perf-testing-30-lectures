# 加餐 04 配套资料

本讲主题：观测与轨迹环境搭建精华：四层数据分工、假健康排障、脱敏评测与 OpenTelemetry 接入。

本目录提供随课样例、最小复跑包、观测与轨迹排障参考，以及原有 Promtail 配置。三阶段案例源码与共享测试数据见公开仓库 [case/customer-service-ticket-system](../../case/customer-service-ticket-system/)；公开仓库不收录云端四机部署脚本与云上运维档案，最小复跑包在 `base/` 中收录本地复跑所需的 Langfuse 与监控栈基础编排。

## 一、随课样例与配置

| 素材 | 用途 |
|---|---|
| [本地端到端脱敏回查样例](samples/加餐04-本地端到端回查样例-20261205.json) | 一笔已脱敏的四源回查记录，供 Docker 不可用时离线对账 |
| [同笔确定性评测记录](samples/加餐04-同笔评测记录-20261205.json) | 与回查样例同一笔的 `EvaluationRecord` 样例 |
| [随课 Alloy 配置](samples/加餐04-Alloy配置-20261205.alloy) | 容器日志经 Alloy 推送 Loki 的随课配置 |
| [观测与轨迹排障参考](samples/加餐04-观测与轨迹排障参考-20261205.md) | 四层数据核对、假健康排障与脱敏边界参考 |
| [单笔跨源回查记录表](samples/加餐04-单笔跨源回查记录表-20261213.md) | 读者填写单笔四源回查结果的模板 |
| [观测环境验收清单](samples/加餐04-观测环境验收清单-20261213.md) | 观测环境逐项验收模板 |
| [异常评测样例集](samples/加餐04-异常评测样例集-20261213.json) | 评测记录生成脚本的异常对账样例 |

## 二、最小复跑包

入口见 [最小复跑包 README](samples/加餐04-最小复跑包-20261205/README.md)。包内包含：

- [评测记录生成脚本](samples/加餐04-最小复跑包-20261205/tools/build_evaluation_record.py) 与离线自测；
- 专用实验库初始化脚本、Langfuse 播种 SQL、Compose 覆盖文件；
- `base/` 下的 Langfuse 与监控栈基础编排、告警规则与夹具，按 README 在仓库根目录执行即可走通“起栈 → 发 1 笔工单 → 四源回查 → 生成逐笔评测记录”。

## 三、参考与源码

| 素材 | 位置 |
|---|---|
| 原有 Promtail 配置 | [加餐04-原有Promtail配置-20261205.yml](references/加餐04-原有Promtail配置-20261205.yml)（已脱敏） |
| Langfuse 自托管说明 | [25 讲参考文档](../25-minimum-tool-combination/references/langfuse-selfhost-readme.md)（基线部署口径，Alloy 迁移见本讲配置与最小复跑包） |
| Prometheus 监控组件说明 | [25 讲参考文档](../25-minimum-tool-combination/references/prometheus-monitoring-readme.md)（基线部署口径，Alloy 迁移见本讲配置与最小复跑包） |
| 观测前脱敏白名单源码 | [case/customer-service-ticket-system/app/harness/audit.py](../../case/customer-service-ticket-system/app/harness/audit.py) |

## 四、使用方式与证据边界

- 先用最小复跑包 README 的“预期结果”表核对 12 个检查点；Docker 不可用时，用两份脱敏样件按离线对账顺序核对，并明确写“未在本机复跑”。
- 1 笔 Mock 样本只验证采集与回查链路，不证明容量、质量或线上可用性；缺失父链、MCP 回包或指标前后差值时，结论只能是 `PARTIAL` 或 `NOT_VERIFIED`。
- 告警规则 13 条是静态规则数，不是 13 条仿真覆盖；`StageServiceDown` 之外的 12 条仍待逐条夹具。
- 公开仓库不收录云端四机部署脚本与云上运维档案；Alloy 替代 Promtail 的本地口径见随课 Alloy 配置和最小复跑包。
