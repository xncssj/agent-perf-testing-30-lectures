# agent-perf-testing-30-lectures

**Author: 7DGroup**

> 《Agent 性能测试实战30讲》课程配套仓库，课程已上架极客时间：[time.geekbang.org/column/intro/101193401](https://time.geekbang.org/column/intro/101193401?tab=intro)。
> 范围：贯穿案例客服工单系统、测试数据集、k6 压测套件、脚本与可复用模板；配套资产按讲次逐步开放，课程正文请在专栏阅读。

<p align="center">
  <img src="https://img.shields.io/badge/k6-v2.x-orange" alt="k6">
  <img src="https://img.shields.io/badge/Python-3.x%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/Docker-compose-blue" alt="Docker">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey" alt="Platform">
  <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-Hans"><img src="https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-green" alt="License: CC BY-NC-SA 4.0"></a>
</p>

## 📌 课程信息

| 项目 | 说明 |
|------|------|
| 课程系列 | 《Agent 性能测试实战30讲》：开篇词 + 导学 + 直播回放 + 30 讲正文 + 结束语，共 33 讲，[已上架极客时间](https://time.geekbang.org/column/intro/101193401?tab=intro) |
| 课程讲师 | 高楼 · 盾山科技 CEO，7DGroup 创始人 |
| 更新节奏 | 连载中，每周一 / 三 / 五更新，已更新 30 / 33 讲 + 直播回放（状态详见下方课程篇目） |
| 课程定位 | 面向测试 / 性能 / 测试开发工程师、Agent 开发工程师、运维工程师与技术管理者的项目实战课：从性能需求到上线验收，用 RESAR 七步法完整做完一个 Agent 性能项目 |
| 贯穿案例 | 一个客服工单系统 + 两次架构升级：Single Agent → Multi-Agent → Workflow/Flow + RAG，业务为「查询并答复指定订单的配送进度」 |
| 核心指标 | TTFT、TPOT、Goodput（有效吞吐）、成功业务成本与四级业务判定（请求成功 / 流程完成 / 业务完成 / 结果合格） |
| 仓库用途 | 存放课程配套资产：案例系统、测试数据集、k6 压测套件、脚本与可复用模板，按讲组织 |
| 当前状态 | 已开放第 01—17 讲的模板与填写区、第 02/03/14/17 讲的 4 份实验数据、第 04—07 讲的 4 张实证图片、第 09/11—20 讲的公开脱敏案例参考、第 12 讲的脚本节选、第 23 讲的性能数据集说明、第 24 讲的门禁判决件与变更附表、第 25 讲的运行证据摘要与工具入口、第 27 讲的开工会五件产物模板与长稳／恢复数据卡、第 28 讲的两周 MVP 数据卡、第 29 讲的压测报告模板与上线验收／发布决策表、第 30 讲的演进路线与维护机制入口、结束语的全课术语表与指标计算公式表，以及三阶段公开案例代码、k6 套件与合成测试数据；导学为概念篇；完整项目源码、测试数据与脚本随对应讲次逐步开放 |

## 📖 课程介绍

接口返回 200，Agent 就完成任务了吗？请求成功不等于业务合格。本课程将"快、稳、准、省"转化为可验收指标，带你掌握 TTFT、TPOT、Goodput 及成功业务成本等关键度量，建立区分流程完成与结果合格的性能判断标准；并通过 RESAR 七步分析法，串联压测数据、执行轨迹与评测结果，从端到端时延拆分到定向 Trace 分析，用证据定位模型推理或编排瓶颈。

课程以查询订单配送进度的客服工单 Agent 为主线：同一业务、两次架构升级（Single Agent → Multi-Agent → Workflow/Flow + RAG），从性能需求到上线验收，完整做完一个 Agent 性能项目。配套提供代码、工单样本、订单与物流快照、压测脚本和实验记录，支持跟着项目动手实践。

**你将获得：**

- 工程方法：即学即用的 Agent 性能七步分析法
- 落地指标：把"快、稳、准、省"转化为具体测试目标
- 项目实例：Agent 性能项目全链路打通（含配套代码）
- 科学评测：串联压测数据、执行轨迹与评测结果
- 复用资产：项目计划、场景设计、测试报告等常用模版

<p align="center">
  <img src="images/course-knowledge-map.png" width="800" alt="《Agent 性能测试实战30讲》知识框架图">
</p>

## 👥 适合谁学

| 人群 | 转变方向 | 学完能做到 |
|---|---|---|
| 测试 / 性能 / 测试开发等工程师 | 从接口压测，走向业务验收 | 完整做完一次性能项目：定指标、设计场景、执行压测，评估容量与稳定性，用业务结果支撑上线验收 |
| Agent 开发工程师 | 从用户喊慢，走向证据定位 | 定位瓶颈，证明优化有效：串联执行轨迹、耗时与结果，排查模型、工具、编排和排队，通过定向实验与复测验证改进 |
| 运维工程师 | 从运行保障，走向容量与稳定性验证 | 用测试证据支撑容量评估与发布验收：结合压测、链路追踪与运行指标，为持续门禁与工具选型提供依据 |
| 技术管理者 | 从投入疑问，走向决策依据 | 算清成本，做出投入判断：理解成功业务成本与优化收益，权衡质量、时延、容量和成本，为上线、资源投入与选型提供依据 |

> 🛡️ 共同收获：用指标、数据和证据，回答 Agent 快不快、稳不稳、能否上线。

<p align="center">
  <img src="images/course-target-audience.png" width="800" alt="《Agent 性能测试实战30讲》适合谁学">
</p>

## 👨‍🏫 讲师介绍

**高楼** · 性能专家，架构级性能解决方案资源专家，盾山科技 CEO，7DGroup 创始人，性能标准撰写人，网名 Zee。

- **20 年以上性能测试分析调优经验**，长期致力于架构级性能测试、容量水位规划、性能瓶颈分析、性能异常等技术方向。
- **工作重心**在 AI Agent 架构设计、AI 大模型与 Agent 应用的非功能工程落地，覆盖 AI 应用的架构设计与选型、性能需求分析与指标定义、性能测试与压测、瓶颈定位与调优、容量规划与稳定性治理、持续评估门禁建设的完整链路。
- 将多年沉淀的 **RESAR 性能分析七步法**升级到 Agent 场景，围绕 TTFT、TPOT、Goodput、成本与质量等指标建立 AI 大模型应用的性能评估体系，能够对多种 AI 主流架构做端到端的性能分析与优化，并带队研发了压测脚本、Trace 分析、Eval 验证等配套工具链。
- 曾带领 **300 人以上的国内外混合团队**，完整交付 **40+ 项目**，多次作为出品人和讲师参与大型技术大会。

## 🎁 购买课程

如需购买《Agent 性能测试实战30讲》（[极客时间课程主页](https://time.geekbang.org/column/intro/101193401?tab=intro)），欢迎扫下方推广二维码下单；下单后请加微信 **wxzuozewei** 并发送你的极客时间 ID，可返现金红包，谢谢支持！

<p align="center">
  <img src="images/course-promo-qr.jpg" width="280" alt="课程推广二维码">
</p>

## 📚 课程篇目

| 讲次 | 标题 | 章节 | 连载状态 |
|---|---|---|---|
| 开篇词 | [Agent 的性能好不好，要拿证据说话](https://time.geekbang.org/column/article/1027150) | 开篇 | ✅ 已更新 |
| [导学](lectures/00-guide/) | [为什么这门课要带你完整做完一个 Agent 性能项目](https://time.geekbang.org/column/article/1027201) | 导学 | ✅ 已更新 |
| 直播回放 | [一次 AI Agent 的性能实战复盘](https://time.geekbang.org/column/article/1028632) | 直播 | ✅ 已更新 |
| [01](lectures/01-http-200-not-business-done/) | [接口返回 200，为什么 Agent 仍然没有完成任务](https://time.geekbang.org/column/article/1027290) | 第一章 必要知识储备 | ✅ 已更新 |
| [02](lectures/02-architecture-performance-risks/) | [都是调模型，不同架构形态，性能风险为什么完全不同？](https://time.geekbang.org/column/article/1028286) | 第一章 必要知识储备 | ✅ 已更新 |
| [03](lectures/03-test-object-layering/) | [测一次请求还是测完整业务，Agent 的测试对象怎么确定？](https://time.geekbang.org/column/article/1028525) | 第一章 必要知识储备 | ✅ 已更新 |
| [04](lectures/04-metrics-selection/) | [TTFT、TPOT、Goodput、质量和成本指标应该怎么选](https://time.geekbang.org/column/article/1030198) | 第一章 必要知识储备 | ✅ 已更新 |
| [05](lectures/05-baseline-and-fingerprint/) | [如何建立可信的 Agent 性能基线？](https://time.geekbang.org/column/article/1030533) | 第一章 必要知识储备 | ✅ 已更新 |
| [06](lectures/06-concurrency-degradation/) | [并发还没有到峰值，为什么 Agent 已经开始退化？](https://time.geekbang.org/column/article/1031841) | 第一章 必要知识储备 | ✅ 已更新 |
| [07](lectures/07-stability-risk-validation/) | [服务没有报错，如何发现 Agent 稳定性出了问题](https://time.geekbang.org/column/article/1032284) | 第一章 必要知识储备 | ✅ 已更新 |
| [08](lectures/08-acceptable-requirements/) | [如何把“快稳准省”变成可验收的需求？](https://time.geekbang.org/column/article/1032920) | 第二章 主项目需求与方案设计 | ✅ 已更新 |
| [09](lectures/09-test-scope/) | [如何设计合适的测试范围？](https://time.geekbang.org/column/article/1033259) | 第二章 主项目需求与方案设计 | ✅ 已更新 |
| [10](lectures/10-plan-data-environment/) | [如何准备测试方案、数据和环境](https://time.geekbang.org/column/article/1034469) | 第二章 主项目需求与方案设计 | ✅ 已更新 |
| [11](lectures/11-scenario-combination/) | [如何组合基准、容量和稳定性场景](https://time.geekbang.org/column/article/1035253) | 第三章 主项目场景、脚本与测试执行 | ✅ 已更新 |
| [12](lectures/12-streaming-load-script/) | [可运行的流式压测脚本长什么样](https://time.geekbang.org/column/article/1036848) | 第三章 主项目场景、脚本与测试执行 | ✅ 已更新 |
| [13](lectures/13-execution-evidence/) | [测试执行过程中记录什么才能让结果更可信](https://time.geekbang.org/column/article/1037493) | 第三章 主项目场景、脚本与测试执行 | ✅ 已更新 |
| [14](lectures/14-pressure-scenario-data/) | [第一步：如何获取并读懂业务压力场景数据](https://time.geekbang.org/column/article/1038524) | 第四章 RESAR 七步分析与优化 | ✅ 已更新 |
| [15](lectures/15-architecture-risk-paths/) | [第二步：如何分析 Agent 执行架构并找到高风险路径](https://time.geekbang.org/column/article/1039069) | 第四章 RESAR 七步分析与优化 | ✅ 已更新 |
| [16](lectures/16-latency-split/) | [第三步：一个任务耗时几十秒，如何拆分端到端任务时间](https://time.geekbang.org/column/article/1039444) | 第四章 RESAR 七步分析与优化 | ✅ 已更新 |
| [17](lectures/17-global-observability/) | [第四步：监控指标很多，如何通过全局可观测性缩小范围](https://time.geekbang.org/column/article/1040081) | 第四章 RESAR 七步分析与优化 | ✅ 已更新 |
| [18](lectures/18-directed-trace-eval/) | [第五步：用定向 Trace 与 Eval 验证性能假设](https://time.geekbang.org/column/article/1040713) | 第四章 RESAR 七步分析与优化 | ✅ 已更新 |
| [19](lectures/19-bottleneck-judgment/) | [第六步：最慢的组件就一定是 Agent 性能瓶颈吗](https://time.geekbang.org/column/article/1041533) | 第四章 RESAR 七步分析与优化 | ✅ 已更新 |
| [20](lectures/20-optimization-regression/) | [第七步：如何确定优化方案并完成可信的回归验证](https://time.geekbang.org/column/article/1041921) | 第四章 RESAR 七步分析与优化 | ✅ 已更新 |
| 21 | [从 Single Agent 扩展到 Multi-Agent，测试方案哪些必须重做？](https://time.geekbang.org/column/article/1043146) | 第五章 架构迁移案例 | ✅ 已更新 |
| 22 | [一个 Agent 超时，为什么整个 Multi-Agent 系统都会被拖垮？](https://time.geekbang.org/column/article/1043996) | 第五章 架构迁移案例 | ✅ 已更新 |
| [23](lectures/23-workflow-rag-test-objects/) | [从动态 Agent 换成 Workflow/Flow，测试对象怎样变化？](https://time.geekbang.org/column/article/1044565) | 第五章 架构迁移案例 | ✅ 已更新 |
| [24](lectures/24-performance-gates/) | [怎样把一次 Workflow/Flow + RAG 工单系统性能测试变成持续评估门禁？](https://time.geekbang.org/column/article/1045686) | 第五章 架构迁移案例 | ✅ 已更新 |
| [25](lectures/25-minimum-tool-combination/) | [工具这么多，怎样从项目问题反推出最小工具组合？](https://time.geekbang.org/column/article/1046238) | 第六章 工具选择与平台建设 | ✅ 已更新 |
| [26](lectures/26-evidence-chain-platform/) | [压测、追踪和评测数据怎样串成证据链，什么时候值得建平台？](https://time.geekbang.org/column/article/1046977) | 第六章 工具选择与平台建设 | ✅ 已更新 |
| [27](lectures/27-kickoff-ten-pitfalls/) | [开工前最容易踩的十大坑，哪些必须提前避开？](https://time.geekbang.org/column/article/1048048) | 第七章 项目落地与演进 | ✅ 已更新 |
| [28](lectures/28-two-week-mvp/) | [两周完成 1.0 版 Agent 性能测试 MVP](https://time.geekbang.org/column/article/1049206) | 第七章 项目落地与演进 | ✅ 已更新 |
| [29](lectures/29-release-acceptance/) | [准备上线了，如何完成一次可信的性能与稳定性验收](https://time.geekbang.org/column/article/1049410) | 第七章 项目落地与演进 | ✅ 已更新 |
| [30](lectures/30-evolution-roadmap/) | 运行三个月，如何制定从脚本到门禁和平台的演进路线 | 第七章 项目落地与演进 | 未更新 |
| [结束语](lectures/31-closing-capabilities/) | 工具会变，如何沉淀不会过时的项目能力 | 结语 | 未更新 |

第 01—20 讲与第 23—30 讲的配套资料已开放，各讲资料入口和使用说明见下方目录；后续资料随课程进度更新。课程正文请在专栏阅读。

## 📂 配套资料目录

| 讲次 | 目录 | 已开放资产 | 更新状态 |
|---|---|---|---|
| 导学 | [lectures/00-guide](lectures/00-guide/) | 暂无（概念篇） | ✅ 已更新 |
| 01 | [lectures/01-http-200-not-business-done](lectures/01-http-200-not-business-done/) | 四级判定表、逐笔复核表、Goodput 与成功业务成本填写区 | ✅ 已更新 |
| 02 | [lectures/02-architecture-performance-risks](lectures/02-architecture-performance-risks/) | 风险动作表、风险登记表、案例二实验数据（Multi-Agent） | ✅ 已更新 |
| 03 | [lectures/03-test-object-layering](lectures/03-test-object-layering/) | 四层测试对象表、口径自查表、时间口径填写区、案例一实验数据（Single Agent） | ✅ 已更新 |
| 04 | [lectures/04-metrics-selection](lectures/04-metrics-selection/) | 工具读数对照表、成本算式表与四约束检查表、指标字典表、成本复算实证图 | ✅ 已更新 |
| 05 | [lectures/05-baseline-and-fingerprint](lectures/05-baseline-and-fingerprint/) | 配对实验计划表、基线指纹表、基线与回归判断填写区、指纹差异实证图 | ✅ 已更新 |
| 06 | [lectures/06-concurrency-degradation](lectures/06-concurrency-degradation/) | 四层并发定义表、调用放大系数估算表、负载模型选择表、容量风险表、调用放大填写区、容量风险填写区、2 份并发换算参数填写区、容量阶梯实证图 | ✅ 已更新 |
| 07 | [lectures/07-stability-risk-validation](lectures/07-stability-risk-validation/) | 风险与验证目标地图、五现象检测口径卡、四层注入矩阵、失效模式表、长稳漂移实证图 | ✅ 已更新 |
| 08 | [lectures/08-acceptable-requirements](lectures/08-acceptable-requirements/) | 性能需求表、SLO 卡片、工单构成与判定字段、验收判定顺序表 | ✅ 已更新 |
| 09 | [lectures/09-test-scope](lectures/09-test-scope/) | 三路径对照表、测试范围策略表、SLO 指标落点表、范围风险清单、公开脱敏架构参考 | ✅ 已更新 |
| 10 | [lectures/10-plan-data-environment](lectures/10-plan-data-environment/) | 方案六件套、数据分层与准备检查、环境清单与版本指纹、方案缺口登记、4 份公开脱敏案例参考 | ✅ 已更新 |
| 11 | [lectures/11-scenario-combination](lectures/11-scenario-combination/) | 场景矩阵、五类场景设计表、阈值与停止条件、公开脱敏场景矩阵／报告／问题清单 | ✅ 已更新 |
| 12 | [lectures/12-streaming-load-script](lectures/12-streaming-load-script/) | 采集线路与场景映射、流式三时刻与采集字段、断流处理与脚本自证、公开脱敏指标文档与脚本节选 | ✅ 已更新 |
| 13 | [lectures/13-execution-evidence](lectures/13-execution-evidence/) | 轮次清单与七项记录、证据包与数据质量说明、对比读数与异常归属、公开脱敏交接单／底稿 | ✅ 已更新 |
| 14 | [lectures/14-pressure-scenario-data](lectures/14-pressure-scenario-data/) | 运行资格核对、四曲线读法、观察项与假设登记、表格明细数据、公开脱敏分析手册与 RESAR 编排手册 | ✅ 已更新 |
| 15 | [lectures/15-architecture-risk-paths](lectures/15-architecture-risk-paths/) | 三层核对与风险标记、候选节点九项检查、假设—节点映射、公开脱敏 S2 底稿 | ✅ 已更新 |
| 16 | [lectures/16-latency-split](lectures/16-latency-split/) | 双口径时间恒等式、单笔时间轴与关键路径、无法归因与成本分母、公开脱敏 S3 底稿、配对表与正式轮报告 | ✅ 已更新 |
| 17 | [lectures/17-global-observability](lectures/17-global-observability/) | 四层职责与同期对照、推理侧证据状态、监控缺口与可疑范围、原表数据、公开脱敏 S4 底稿 | ✅ 已更新 |
| 18 | [lectures/18-directed-trace-eval](lectures/18-directed-trace-eval/) | 公开脱敏 S5 定向验证底稿与跨讲参考 | ✅ 已更新 |
| 19 | [lectures/19-bottleneck-judgment](lectures/19-bottleneck-judgment/) | 公开脱敏 S6 瓶颈判定底稿、场景链根因分析与跨讲参考 | ✅ 已更新 |
| 20 | [lectures/20-optimization-regression](lectures/20-optimization-regression/) | 公开脱敏 S7 优化回归底稿、2026-11-06 补证记录与跨讲参考 | ✅ 已更新 |
| 23 | [lectures/23-workflow-rag-test-objects](lectures/23-workflow-rag-test-objects/) | 性能数据集说明（契约构成、用例池派生、黄金用例与预检结论） | ✅ 已更新 |
| 24 | [lectures/24-performance-gates](lectures/24-performance-gates/) | 门禁判决件（首跑／权威／阻断／放行）、W5 变更配对附表；关联门禁代码与三态校验 | ✅ 已更新 |
| 25 | [lectures/25-minimum-tool-combination](lectures/25-minimum-tool-combination/) | 八轮运行证据摘要、配对附表、流式专项摘要、工具缺口与观测环境说明；本机隔离运行入口 | ✅ 已更新 |
| 26 | [lectures/26-evidence-chain-platform](lectures/26-evidence-chain-platform/) | 四源取证样例与缺失清单、W5 变更与直连网关配对附表、观测环境说明、截图采集记录、三份运行摘要 | ✅ 已更新 |
| 27 | [lectures/27-kickoff-ten-pitfalls](lectures/27-kickoff-ten-pitfalls/) | 开工会五件产物模板（判定／指纹／场景与欠条／配对申请／平台决策）、阶段一长稳补证、阶段二三长稳与阶段二恢复读数、W5 变更配对、四源取证样例 | ✅ 已更新 |
| 28 | [lectures/28-two-week-mvp](lectures/28-two-week-mvp/) | 阶段二与容量窗数据卡、变更复测与四源取证窗数据卡；排期与验收入口 | ✅ 已更新 |
| 29 | [lectures/29-release-acceptance](lectures/29-release-acceptance/) | 压测报告模板、上线验收报告与发布决策表；数据卡、配对附表与四源取证入口 | ✅ 已更新 |
| 30 | [lectures/30-evolution-roadmap](lectures/30-evolution-roadmap/) | 演进路线与维护机制入口：问题清单、取数与工具缺口、交接单、压测报告、观测环境与云窗入口 | ✅ 已更新 |
| 结束语 | [lectures/31-closing-capabilities](lectures/31-closing-capabilities/) | 全课术语与缩写解释表、指标计算公式表；全课配套资产入口汇总 | ✅ 已更新 |

模板中的空白用于项目填写，“示意”“待测”“未验证”均不代表已完成实验；图片和历史汇总不等同于已提供逐笔原始数据。

## 🧩 公开案例代码

[case/customer-service-ticket-system](case/customer-service-ticket-system/) 提供主线客服工单系统的可运行公开子集：三阶段 Agent 源码、共享 Harness、前端、Java 订单物流服务、k6 压测套件和合成测试数据。默认使用 Mock 模型，不包含云上部署、运维台账、原始证据、账单截图与内部规格。

## 🧭 使用方式

1. 在[极客时间专栏](https://time.geekbang.org/column/intro/101193401?tab=intro)阅读正文，按正文中的配套资料提示找到对应讲次目录。
2. 本仓库只提供可运行或可复用的资产，不重复正文讲解。
3. 各讲资产以该讲目录内的 README 为准。
4. 本仓库资料采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-Hans) 授权：仅限学习交流等非商业用途，禁止商业再分发；转载需署名 7DGroup，并以相同协议共享。

## ⚖️ 版权与授权

本仓库全部内容（文档、模板、代码与数据集）版权归 **7DGroup** 所有，采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-Hans)（署名-非商业性-相同方式共享 4.0 国际）许可协议授权，完整法律文本见 [LICENSE](LICENSE)。

- ✅ 允许：学习、教学与研究等非商业用途的使用、复制与传播
- ❌ 禁止：未经授权的商业使用与再分发
- 🔁 条件：转载须署名 7DGroup 并注明本仓库链接，衍生作品须以相同协议共享
- 📖 课程正文（极客时间专栏文章）不在本授权范围内，版权归极客时间及作者所有

## 📄 相关链接

- [k6 官方文档](https://grafana.com/docs/k6/latest/)
- [grafana/k6 GitHub 仓库](https://github.com/grafana/k6)
- [Langfuse（LLM 观测平台）](https://github.com/langfuse/langfuse)
- [Prometheus 监控系统](https://prometheus.io/)
- 课程《Agent 性能测试实战30讲》：[极客时间课程主页](https://time.geekbang.org/column/intro/101193401?tab=intro)；购买返现方式见上方[🎁 购买课程](#-购买课程)小节

## 📮 关注公众号

微信公众号 **7DGroup**：性能工程实战内容，作者动态与课程配套资料动态。

<p align="center">
  <img src="images/wechat-7dgroup-qr.jpg" width="180" alt="7DGroup 微信公众号二维码">
</p>

- 📣 微信公众号：**7DGroup**
- 📚 课程配套代码组织：[github.com/xncssj](https://github.com/xncssj)（本仓库所在组织）
- 🏢 主组织：[github.com/7dgroup-ai](https://github.com/7dgroup-ai)
