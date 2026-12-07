# 加餐 01 配套资料

本讲主题：k6 压测工具首跑精华：安装、脚本生命周期、负载模型与阈值判定？

本目录提供随课首跑最小样件，供读者无需拉起完整客服工单后端，即可在本机完成正常与报错两轮 k6 首跑。本目录不包含正文图片，`k6-suite` 共享套件与案例代码以 `case/` 下现行源码为准。

## 随课首跑样件

| 参考 | 用途 |
|---|---|
| [首跑样件说明](samples/加餐01-首跑最小样件/README.md) | 文件清单、版本要求与快速复现步骤 |
| [本地测试服务](samples/加餐01-首跑最小样件/echo_server.py) | 纯 Python 标准库本地回显服务（`127.0.0.1:8899`） |
| [最小门禁脚本](samples/加餐01-首跑最小样件/first.js) | 1 VU、5 秒、错误率与时延双阈值 |
| [正常路径参考摘要](samples/加餐01-首跑最小样件/summary-pass.json) | 5/5 通过、P95 `11.84ms`、退出码 `0` |
| [错误路径参考摘要](samples/加餐01-首跑最小样件/summary-fail.json) | 0/5 通过、P95 `3.73ms`、退出码 `99` |

## 相关案例代码

| 入口 | 用途 |
|---|---|
| [k6 套件说明](../../case/customer-service-ticket-system/testing/k6-suite/README.md) | 发压主链与门禁判定入口 |
| [容量阶梯场景工厂](../../case/customer-service-ticket-system/testing/k6-suite/scenarios/c1.js) | 容量阶梯场景 |
| [阶段三适配器](../../case/customer-service-ticket-system/testing/k6-suite/stages/stage3.js) | 阶段三请求适配 |
| [离线断言自测脚本](../../case/customer-service-ticket-system/testing/k6-suite/selfcheck.mjs) | 判定逻辑离线自测 |
| [三态门禁汇总脚本](../../case/customer-service-ticket-system/testing/k6-suite/orchestrator/verify-run.py) | 运行摘要三态校验 |
| [本地场景封装脚本](../../case/customer-service-ticket-system/testing/k6-suite/run-scenario.sh) | 本地场景启动入口 |
| [云窗入口说明](../25-minimum-tool-combination/references/lab-window-entry.md) | 云端受控执行与回传职责 |

## 使用方式与证据状态

1. 先在本机完成正常与报错两轮复跑，核对退出码 `0` 与 `99`；新跑摘要统一输出到独立的 `out/` 子目录，避免覆盖参考原件。
2. 参考摘要为 2026-12-05 本机实跑原件，仅用于验证门禁与退出码行为，不用于容量结论。
3. k6 套件与案例代码以 `case/` 下现行源码为准，本目录不再重复存放。
4. 正文与完整讲解请在专栏阅读。
