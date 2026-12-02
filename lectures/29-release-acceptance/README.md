# 第 29 讲配套资料

本讲主题：准备上线了，怎样完成一次可信的性能与稳定性验收？

本目录提供上线验收报告与发布决策表的可复用模板，以及正文引用的数据卡入口，对应正文中的五项验收指标、五类压测场景、四种上线结论、七字段整改项与三方签字。本目录不包含正文图片、完整云上运维脚本或逐笔原始产物。

## 模板

| 模板 | 用途 |
|---|---|
| [压测报告模板](templates/load-test-report-template.md) | 从执行前信息到结论的正式压测报告骨架，含门禁三态与上线验收节 |
| [上线验收报告与发布决策表](templates/release-checklist.md) | 验收范围、五项结果、场景覆盖、缺口清单、七字段整改项、三项联动回滚、发布决策与签字 |

## 案例数据卡与参考（公开脱敏版）

| 参考 | 用途 |
|---|---|
| [阶段二与容量窗数据卡](../28-two-week-mvp/references/w1-capacity-data-card-20261103.md) | 阶段二基线、六档容量、长稳与恢复读数 |
| [变更复测与四源取证窗数据卡](../28-two-week-mvp/references/w5w9-data-card-20261104.md) | 单变量变更复测、门禁双判、四源取证样例与回滚对账 |
| [阶段二、三连续长稳数据卡](../27-kickoff-ten-pitfalls/references/stage23-soak-data-card-20261105.md) | 164.7 分钟连续长稳、两段门禁与全局窗聚合 |
| [阶段一真实模型轮收尾交接单](../13-execution-evidence/references/closeout-handoff-20261014v12real1.md) | 阶段一七轮门禁与读数 |
| [三阶段全场景压测报告](../11-scenario-combination/references/three-stage-load-test-report-20260926.md) | 三阶段压测结论 |
| [问题清单](../11-scenario-combination/references/issue-register.md) | 跨讲问题与缺口登记 |
| [压测前检查清单](../10-plan-data-environment/references/pre-test-checklist.md) | 开跑前检查 |
| [直连网关配对逐笔表](../26-evidence-chain-platform/references/direct-gateway-pairing-20261104.md) | 三阶段直连／网关逐笔对照 |
| [W5 变更配对逐笔表](../27-kickoff-ten-pitfalls/references/change-pairing-w5-20261104.md) | 变更复测 50 笔逐笔配对 |
| [四源取证样例](../26-evidence-chain-platform/references/four-source-evidence-sample-20261104.md) | 18 样本四源覆盖与缺失清单 |
| [k6 套件说明](../../case/customer-service-ticket-system/testing/k6-suite/README.md) | 发压主链与门禁判定入口 |

## 使用方式与证据状态

1. 两份模板为可复用骨架，空白处用于项目填写；示例与占位不代表已完成实验。
2. 五项验收与五类场景的案例读数只在当前版本指纹下成立；生产环境容量、生产长周期、公网路径与阶段覆盖按不可推算处理。
3. 容器探活恢复不等于业务恢复稳定；在途请求最终状态未验证前，恢复项只能写未验证。
4. 完整安全判定按未验证登记，上线时三层证据缺哪层就写哪层未验证。

## 参考章节与使用说明

- 参考课程第 29 讲「进验收会前，先把三件事定下来」「把 SLO 拆成五项可核对的指标」「五类压测场景，每项都要有证据兜底」「压测环境的数据，怎么安全过渡到生产」「上线验收的四种结论怎么判」「怎么写验收报告和发布决策表」「验收查出的五类缺口怎么处理」。
- 正文与完整讲解请在专栏阅读。
