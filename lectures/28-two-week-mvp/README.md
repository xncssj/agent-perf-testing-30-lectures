# 第 28 讲配套资料

本讲主题：只有两周时间，怎样完成第一版 Agent 性能测试 MVP？

本目录提供两周 MVP 排期、角色分工与验收清单所对应的案例数据卡和配套入口，对应正文中的三栏登记、十天四段排期、脚本／AI／人分工与十二条验收清单。本目录不包含正文图片、完整云上运维脚本或逐笔原始产物。

## 案例数据卡（公开脱敏版）

| 参考 | 用途 |
|---|---|
| [阶段二与容量窗数据卡](references/w1-capacity-data-card-20261103.md) | 阶段二基线、六档容量、长稳与恢复读数 |
| [变更复测与四源取证窗数据卡](references/w5w9-data-card-20261104.md) | 单变量变更复测、门禁双判、四源取证样例与回滚对账 |

## 相关案例代码与登记

| 入口 | 用途 |
|---|---|
| [压测前检查清单](../10-plan-data-environment/references/pre-test-checklist.md) | 开跑前检查 |
| [问题清单](../11-scenario-combination/references/issue-register.md) | 跨讲问题与缺口登记 |
| [阶段一真实模型轮收尾交接单](../13-execution-evidence/references/closeout-handoff-20261014v12real1.md) | 阶段一七轮门禁与读数 |
| [三阶段全场景压测报告](../11-scenario-combination/references/three-stage-load-test-report-20260926.md) | 三阶段压测结论 |
| [W5 变更配对逐笔表](../27-kickoff-ten-pitfalls/references/change-pairing-w5-20261104.md) | 变更复测 50 笔逐笔配对 |
| [直连网关配对逐笔表](../26-evidence-chain-platform/references/direct-gateway-pairing-20261104.md) | 三阶段直连／网关逐笔对照 |
| [四源取证样例](../26-evidence-chain-platform/references/four-source-evidence-sample-20261104.md) | 18 样本四源覆盖与缺失清单 |
| [k6 套件说明](../../case/customer-service-ticket-system/testing/k6-suite/README.md) | 发压主链与门禁判定入口 |

## 使用方式与证据状态

1. 排期、角色分工与验收清单为本讲方法组合，尚未作为完整 MVP 实跑过一遍，实际用起来按团队情况调整。
2. 阶段一正式场景的容量与 30 分钟级长时间稳定性是已闭合的存量结论；正式全时长按缺口另行登记。
3. 数据卡只证明对应窗口的结论边界；生产环境容量、生产长周期与公网路径不推算。
4. 变更复测只证明变更、复测、回滚链路成立，不宣称优化有效。

## 参考章节与使用说明

- 参考课程第 28 讲「先把三栏分开，再谈排期」「裁剪原则：两周只做三件事」「十天的排期：四个阶段怎么走」「角色分工：人加 AI 怎么分」「MVP 验收清单：两周结束逐条勾」。
- 正文与完整讲解请在专栏阅读。
