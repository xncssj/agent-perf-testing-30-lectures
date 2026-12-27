# 加餐 05 云端双通道 SSH 隧道入口说明（公开版）

本文件说明加餐 05 正文与素材清单提到的 `ops/scripts/tunnel.sh`。该脚本把云端观测栈与 MySQL 只读映射到本机，供本地 MCP 数据面工具查询；脚本依赖控制机地址、SSH 账号与私钥配置，未随公开仓库发布，本文件只提供职责、端口与使用边界说明。

## 双通道与端口映射

| 通道 | 远端目标 | 本机监听端口 | 用途 |
|---|---|---|---|
| `obs` | 云端 Prometheus | `127.0.0.1:9290` | 指标与抓取目标查询 |
| `obs` | 云端 Langfuse | `127.0.0.1:3020` | 轨迹与观测查询 |
| `obs` | 云端 Loki | `127.0.0.1:9310` | 日志只读查询 |
| `obs` | 云端 Grafana | `127.0.0.1:3021` | 人工看看板，Agent 数据面不依赖 |
| `mysql` | 经跳板转发至依赖机 MySQL | `127.0.0.1:3307` | 只读账号查询 |

端口刻意避开本地观测栈占用的 `9190`、`3000`、`3001`、`3100`，两套环境可以同时存在；所有转发只绑定 `127.0.0.1`，不对外暴露。

## 命令与运行条件

```bash
bash ops/scripts/tunnel.sh up
bash ops/scripts/tunnel.sh status
bash ops/scripts/tunnel.sh down
```

- `up` 在后台启动 `obs` 与 `mysql` 两条 SSH 隧道，进程号与日志写入本地 `.runtime/tunnel/`。
- `status` 检查进程状态并逐个探测本机端口；连云端查数前先执行 `status`，隧道断开时查询可能返回空结果或误连本地环境。
- 控制机地址、SSH 用户与私钥路径由本地 `.runtime/` 配置提供，不进入公开仓库；脚本以 `BatchMode` 运行，私钥若带口令须先加入 `ssh-agent`。

## 公开边界

- 云端内网地址、SSH 账号、私钥与完整部署脚本不在公开仓库发布；本文件不替代源码。
- 本地复现观测栈与单笔回查请使用[加餐 04 最小复跑包](../../supplement-04-observability-trace-setup/samples/加餐04-最小复跑包-20261205/README.md)。
- 无云账号的离线练习请使用[加餐 03 / 05 共用脱敏教学包](../../supplement-03-cloud-isolated-window/samples/加餐03-05-脱敏教学包-20261014-v12-real1-b0/README.md)。
