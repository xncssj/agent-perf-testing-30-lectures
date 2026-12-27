# Agent 工作台 MCP 工具层与操作审批矩阵

> 版本：v1.7（2026-09-25）
>
> 定位：把实验室的**运维、自动化部署、压测、监控、分析**五类操作统一为 Agent 可调用的 MCP 工具层，落实「模型是大脑，MCP 是手脚，安全护栏是免疫系统，日志/告警/工单/CMDB 是神经；只读先放开，写操作走审批，能回滚比能自动重要」。
>
> 依据：部署方案给出原则与分级；本文件是工具契约与操作级细则的单一事实源。模板由一份真实 Windows 运维样例改造而来（风险点评见第 6 节）。本目录只覆盖运维工具层的配置与纪律，不展开 MCP 协议与工具设计。
>
> 状态：**数据面六件全部联调通过（2026-09-25/26 云窗口）**——`prometheus-cloud-readonly`（13/13 目标 up、带 `run_id` 的 k6 真实序列）、`loki-readonly`（云日志真实行）、`langfuse-cloud-readonly`（修复 Host 白名单后握手与 `listObservations` 通过）、`mysql-readonly`（账号权限正反验证；包 `query` 工具缺陷见第 8 节）、`ssh-ops`（服务端命令白名单只读收敛实测生效）、`aliyun-cloud-readonly`（MCP 核心已创建，describe 正向＋写拒绝反向实测通过）；`evidence-readonly`、`lab-ops` 两个 façade 仍待自研（占位配置防误启用）。

## 1. 工作台架构与三条硬原则

数据消费四轨（指标轨同一 Prometheus，口径一致）：

- **人看 Grafana**：预置看板（k6 压测、Agent 概览、压测环境资源总览），Grafana 不在 Agent 数据链路上；
- **Agent 直查 Prometheus**：`prometheus-readonly` 直连 Prometheus（不经 Grafana），指标与抓取目标可查（包无告警/规则查询工具，告警经看板或 Prometheus `/alerts` 页）；
- **Agent 日志查询**：`loki-readonly` 直连 Loki（不经 Grafana），`job` 标签与指标轨同名对齐；
- **ndjson 证据包**：`monitor-env.sh`/`monitor-biz.sh` 的 run 级取证文件随证据归档，与实时看板互不替代。

五域到 MCP 服务器的映射：

| 工作台域 | MCP 服务器 | 面 |
|---|---|---|
| 运维 | `mysql-readonly`、`ssh-ops`、`aliyun-cloud-readonly`（云资源只读观测） | 数据面 |
| 自动化部署 | `lab-ops`（`up`/`sync_agent`/`extend`/`down`，待自研） | 控制面 |
| 压测 | `lab-ops`（`preflight`/`run`，待自研）；k6 不经 MCP 直接触发（见 3.4） | 控制面 |
| 监控 | `prometheus-readonly`/`prometheus-cloud-readonly`（指标/目标）、`langfuse-readonly`（Trace）、`loki-readonly`（日志） | 数据面 |
| 分析 | `evidence-readonly`（待自研），复用 `prometheus-readonly`/`langfuse-readonly`/`loki-readonly`/`mysql-readonly` | 数据面 |

三条硬原则，任何后续实现不得违背：

1. **数据面全只读**：数据面工具不改变任何系统状态，直接放行（L0）。「读得到」先全面放开，让 Agent 具备完整的观察与归因能力。
2. **控制面单通道**：一切变更只经 `lab.sh` 一条通道执行——预算闸门、run_id 唯一性、回执核对、Mock 恢复、自动释放兜底全部长在脚本里；`lab-ops` 只是参数包装器，不复制、不改写、不绕过任何闸门。不存在「MCP 直连 docker/terraform/k6」的第二通道。
3. **写工具必须人工确认**：`lab-ops` 的 L1–L3 工具要求 MCP 客户端开启逐工具调用确认（human-in-the-loop）；确认机制因客户端而异，无法强制确认的客户端不得配置 `lab-ops`（见第 8 节）。

## 2. MCP 服务器清单

| 服务器 | 实现状态 | 面 | 级别 | 网络路径 |
|---|---|---|---|---|
| `mysql-readonly` | 社区包 `@teolin/mcp-local-mysql@3.3.9`（源自样例，已钉版） | 数据面 | L0 | 本机 3307 经 SSH 隧道 → sut-agent → `dep-services:3306`（安全组仅放行 sut-agent 到 3306） |
| `ssh-ops` | 社区包 `@fangjunjie/ssh-mcp-server@1.9.2`（2026-09-25 钉版并联调；连接文件 schema 已核验：对象格式 `名称 → {host, port, username, privateKey, commandWhitelist…}`） | 数据面（用途只读；服务端 `commandWhitelist` 正则**全匹配**强制收敛，管道等 shell 控制符在白名单模式下被禁止，写命令实测被拒） | L0 + 逐条确认 | 仅控制机跳板一条连接 |
| `prometheus-readonly` | 社区包 `prometheus-mcp-server@1.0.1`（已钉版） | 数据面 | L0 | 本机形态 `127.0.0.1:9190`（本地栈）；云上形态 `prometheus-cloud-readonly` 指向 `127.0.0.1:9290`（`tunnel.sh` obs 通道映射 obs-stack Prometheus） |
| `langfuse-readonly` | 官方内置端点（Langfuse v4 `/api/public/mcp`，HTTP 传输 + 项目密钥 Basic Auth） | 数据面（读写默认全开，须客户端 allowlist 限只读，见第 6 节） | L0 | 本机形态 `127.0.0.1:3000`（本地栈）；云上形态 `langfuse-cloud-readonly` 指向 `127.0.0.1:3020`（`tunnel.sh` obs 通道映射 obs-stack Langfuse） |
| `loki-readonly` | 自研 façade（本仓库 [loki-readonly/server.py](loki-readonly/server.py)，Python 3 标准库，零第三方依赖） | 数据面 | L0 | 云上形态 `LOKI_BASE_URL=http://127.0.0.1:9310`（`tunnel.sh` obs 通道 → obs-stack Loki `3100`）；本机形态 `http://127.0.0.1:3100`（本地栈） |
| `aliyun-cloud-readonly` | 阿里云官方代理 [alibabacloud.mcp-proxy@0.2.17](https://pypi.org/project/alibabacloud-mcp-proxy/)（Apache-2.0，上游 [aliyun/alibabacloud-api-mcp-server](https://github.com/aliyun/alibabacloud-api-mcp-server)） | 数据面（`--allow-tools` + `--safety-policy` 收敛为 `*Describe*` 只读，代理、safety-policy 与 RAM 只读用户三层强制，2026-09-26 实测生效） | L0 | 操作者本机 → 账号级 MCP 核心专属端点（占位示例：`https://<region>.aliyuncs.com/id/<mcp-core-id>/mcp`），不经实验室私网 |
| `evidence-readonly` | 待自研 façade（契约见 3.3） | 数据面 | L0 | ossutil 与 `.runtime` 本地产物 |
| `lab-ops` | 待自研 façade（契约见 3.2） | 控制面 | 按工具 L0–L3 | 本机执行 `lab.sh` |

Grafana 不配置 MCP、不签发服务账号 token：看板是给人看的（浏览器经跳板隧道访问 3001），Agent 取数一律直查 Prometheus，两者同源同口径。配置模板 `mcp.ops.example.json` 中，`langfuse-readonly`/`langfuse-cloud-readonly` 是 HTTP 型服务器（`url` + `headers`），其余是 stdio 型（`command` + `args`）；两个 façade 使用 `example.invalid` 占位包名（与 compose 预留组件同一惯例），拿到真实实现前不会启动。`aliyun-cloud-readonly` 的只读收敛在代理 `--safety-policy` 与 RAM 只读用户两层执行，不依赖客户端 allowlist——是清单中唯一在 MCP 客户端之外仍有服务端强制的服务器。

## 3. 工具契约与审批映射

### 3.1 操作分级总矩阵（单一事实源）

| 级别 | 定义 | 典型操作 | 对应 MCP 工具 | 审批要求 | 留痕 | 回滚 |
|---|---|---|---|---|---|---|
| L0 只读 | 不改变系统状态 | 库表查询、指标/日志/Trace/证据查看、询价与指纹 | `mysql-readonly`、`ssh-ops`（服务端白名单只读命令）、`prometheus-readonly`、`loki-readonly`、`langfuse-readonly`（只读 allowlist）、`aliyun-cloud-readonly`（safety policy `*Describe*` 只读，实测生效）、`evidence-readonly`、`lab-ops` 的 `quote`/`facts` | 直接放行（`ssh-ops` 逐条确认） | MCP 客户端会话记录 | 无需 |
| L1 低风险写 | 可即时恢复的配置变更 | `sync-agent`、`preflight` | `lab-ops` 的 `sync_agent`/`preflight` | 客户端确认 + 变更前后 preflight 自证 | `.runtime/` 配置与 `preflight/stageN.ok` | 旧值重新 `sync-agent` |
| L2 负载与故障 | 改变负载或注入故障 | `run` 全场景、`recovery` 注入、`real-smoke` | `lab-ops` 的 `run` | 客户端确认 + 全新 `run_id`；`real-smoke` 限 1–20 笔 | `run-manifest.json`、运行日志、熔断事件 | 熔断自动停压；Mock 无条件恢复 |
| L3 资源与销毁 | 产生或销毁云资源 | `up`/`extend`/`down`；EIP 申请/绑定、安全组变更（2026-09-25 补充） | `lab-ops` 的 `up`/`extend`/`down` | 客户端确认 + 脚本内价格闸门（超限仍须 `--approve-over-budget`）；`down` 须回执齐全；EIP/安全组变更须显式人工授权 | `quote.json`、`teardown-verification.json` | 自动释放兜底；运行层可整体重建 |

### 3.2 `lab-ops` 工具契约（控制面 façade，待自研）

| 工具 | 级别 | 参数 | 对应命令 |
|---|---|---|---|
| `quote` | L0 | `hours` | `lab_meta.py quote`（实时询价） |
| `facts` | L0 | — | 四节点指纹采集 |
| `preflight` | L1 | `stage: 1\|2\|3` | `lab.sh preflight --stage N` |
| `sync_agent` | L1 | `stage` | `lab.sh sync-agent --stage N` |
| `run` | L2 | `stage`、`scenario: b0\|c1\|s1\|e1\|e2\|recovery\|real-smoke`、`run_id`、可选 `minutes/pattern/turns/count/cold/mode` | `lab.sh run …`（场景白名单与参数校验在脚本内） |
| `extend` | L3 | `hours`、`approve_over_budget: bool` | `lab.sh extend --hours N [--approve-over-budget]` |
| `up` | L3 | `approve_over_budget: bool` | `lab.sh up [--approve-over-budget]` |
| `down` | L3 | — | `lab.sh down` |

实现约定：`run` 是长任务（`s1` 可达 720 分钟），façade 必须**异步化**——提交后立即返回 `run_id` 与日志路径，或仅在 MCP 层开放短场景，实现时二选一并写入工具描述。所有工具透传 `lab.sh` 退出码与 stderr，不在 façade 内吞错误。

### 3.3 数据面工具契约

- `prometheus-readonly`（实际工具名，2026-09-25 联调实测修正）：`prom_query`（即时 PromQL）、`prom_range`（范围查询，`start`/`end` 用 RFC3339，`step` 必填如 `15s`）、`prom_discover`（指标发现）、`prom_metadata`（指标元数据）、`prom_targets`（抓取目标与健康）——包不支持告警/规则查询，告警经 Grafana 看板或 Prometheus 页面 `/alerts` 查看；连接目标经 `PROMETHEUS_URL` 注入（包不识别 `PROMETHEUS_BASE_URL`，联调实测踩坑）。**k6 远程写序列在运行结束后会写 stale marker，即时查询取不到值，须按运行窗口做范围查询并用 `run_id`/`stage` 标签过滤**（如 `k6_business_total_total{run_id="…"}`）。
- `langfuse-readonly`（官方工具名，2026-09-25 实测工具面共 82 个且读写混合）：只读子集建议 allowlist 为 `listObservations`/`getObservation`/`getObservationFilterSchema`/`getObservationFilterValues`/`listPrompts`/`getPrompt`/`listScores`/`listDatasets`/`queryMetrics`/`getHealth`——**客户端 allowlist 红线必须执行**；当前客户端注册未启用工具级 allowlist，依赖人工纪律，待核验客户端 allowlist 能力后补配（见第 8 节）。
- `loki-readonly`（自研工具名）：`query_range`（按时间窗 LogQL 查询，日志侧主力）、`query`（单点查询）、`labels`/`label_values`（先探明有哪些日志流再下查询）、`series`（列序列）；全部只读 GET，路径与标签名做白名单校验，连接目标经 `LOKI_BASE_URL` 注入。`job` 标签为 compose 服务名（与 Prometheus 抓取 job 名一致），Java 服务另有 `level`、网关访问行另有 `status` 低基数标签；日志保留 7 天，跨窗口对比走证据包（监控方案 §4.7）。
- `aliyun-cloud-readonly`（经代理调用阿里云 OpenAPI，2026-09-26 实测）：唯一工具 `AlibabaCloud___CallCLI`，收 `command` 字符串（aliyun CLI 命令）与可选 JMESPath 输出过滤；只读收敛实测为服务端 safety-policy `*Describe*=allow,*=deny`——`DescribeInstances` 正向返回实例清单，`StartInstance` 与跨产品 `ram ListUsers` 被服务端以 `rule: *` 拒绝（RAM 只读用户为其下再兜一层）。用于选区库存复核、窗口内实例巡检与 `down` 后的交互式无遗留核对。它不替代 `lab.sh` 内的询价闸门与 `teardown-verification.json`：闸门仍在脚本内生效，MCP 查询仅作观察。
- `evidence-readonly`（待自研，契约）：`list_runs()`、`get_manifest(run_id)`、`get_run_summary(run_id)`、`get_receipt(run_id)`、`compare_runs(run_id_a, run_id_b)`——分析域的主体工具，交叉引用观测与业务数据完成归因。
- `mysql-readonly`：库表只读查询，账号权限即边界。
- `ssh-ops`：跳板机上的只读排障命令（`docker ps/logs/stats`、`df`、`free`、本机端点 `curl`）；只读收敛落在服务端 `commandWhitelist`（全匹配正则，写命令实测被直接拒绝，见 3.4 与第 6 节），变更操作一律走 `lab-ops`。

### 3.4 k6：有现成 MCP，但不接入为触发通道

社区存在 [QAInsights/k6-mcp-server](https://github.com/QAInsights/k6-mcp-server)（本地执行 k6，工具仅 `execute_k6_test`/`execute_k6_test_with_options`；项目极早期，仅个位数提交），Grafana 侧另有面向 Grafana Cloud k6 的性能 MCP（未核验细节）。本实验室**不接入任何 k6 触发类 MCP**：压测触发必须走 `lab-ops` → `lab.sh` → 隔离运行器（独立 Run ID、环境/业务监控、熔断与证据链），直接 `execute` k6 会绕过全部护栏与留痕，违背控制面单通道原则。k6 结果的读取由 `prometheus-readonly`（`k6_*` 序列）与 `evidence-readonly`（run 产物）承担。

## 4. 配置模板与密钥注入

```bash
# 1. 建立隧道（v1.6 起）：tunnel.sh 统一建立并后台守护 obs/mysql 两条 SSH 通道
#    obs 通道：9290→云 Prometheus 9190、3020→云 Langfuse 3000、9310→云 Loki 3100、3021→云 Grafana 3001（人看）
#    mysql 通道：3307→dep-services 3306（经 sut-agent 两跳）
bash ops/scripts/tunnel.sh up && bash ops/scripts/tunnel.sh status
# 端口与本地 monitoring 栈（9190/3000/3001/3100）刻意错开，本机栈与云隧道可并存
# aliyun-cloud-readonly 无需隧道：从操作者本机直连阿里云 OpenAPI 公网端点，与 aliyun CLI 同路径

# 2. 把模板并入本机 MCP 客户端配置，替换 REPLACE_WITH_* 占位符；
#    本机运行时无需隧道，prometheus-readonly 直接指向本机 monitoring 栈的 127.0.0.1:9190；
#    lab-ops/evidence-readonly 的路径指向本仓库 ops 与其 .runtime；
#    ssh-ops 的 --config-file 指向 .runtime/ssh-ops-connections.json（不入库）。
# 3. 客户端重启后验证：mysql-readonly 执行 SELECT 1；prometheus-cloud-readonly 执行 prom_targets；
#    langfuse-readonly 执行 listObservations；aliyun-cloud-readonly 查询 ECS 实例列表。
```

预期结果：数据面只读查询成功返回；`mysql-readonly` 的任何 `INSERT/UPDATE/DELETE/DDL` 被 MySQL 以权限错误拒绝；`langfuse-readonly` 在 allowlist 外的写工具不可见；`aliyun-cloud-readonly` 的写类调用被代理 safety policy 拒绝且痕迹落在 `.runtime/aliyun-mcp.log`；`lab-ops` 的写工具在客户端弹出确认。`ssh-ops-connections.json` 只写控制机跳板一条连接（格式以该 MCP 服务端官方文档为准），私钥路径单独指向 `.runtime/`，不写口令；`.runtime/` 已被 Git 忽略。

## 5. 只读凭据的人工准备（MySQL、Langfuse 与阿里云只读 RAM 用户）

**MySQL 只读账号**——在 dep-services 的 MySQL 容器内执行一次（口令写入 `.runtime/` 下的密钥文件，不入库）：

```sql
CREATE USER 'lab_reader'@'%' IDENTIFIED BY '<强口令>';
GRANT SELECT ON order_logistics.* TO 'lab_reader'@'%';
GRANT SELECT ON cs_agent.* TO 'lab_reader'@'%';
FLUSH PRIVILEGES;
```

**Langfuse 项目密钥**——复用运行环境中的项目公钥/私钥（`pk-lf-…`/`sk-lf-…`），`Authorization: Basic base64(pk:sk)`。

**阿里云只读 RAM 用户**——为 `aliyun-cloud-readonly` 单独创建，不复用操作者主凭证（主凭证含 VPC/ECS/OSS/RAM 创建权限，进入 MCP 进程即构成对 `lab.sh` 闸门的旁路）：

1. RAM 控制台创建用户（如 `lab_cloud_reader`），仅授予系统策略 `AliyunOpenAPIMCPServerStaticCredentialAccess`（代理经 IMS 换发 Bearer Token 与服务发现所需）与 `AliyunECSReadOnlyAccess`；
2. 为该用户创建 AccessKey，写入 `.runtime/aliyun-mcp.env`（不入库）：`ALIBABA_CLOUD_ACCESS_KEY_ID`、`ALIBABA_CLOUD_ACCESS_KEY_SECRET`；
3. 并入客户端配置时把两个值填入 `aliyun-cloud-readonly` 的 `env` 占位符（与 `lab_reader` 口令同一处置方式）。

不使用 root/管理员凭据：样例用 root 直连数据库，任何模型幻觉生成的写语句都会直接生效；只读账号把误操作上限压到「读错数据」，配合第 3 节审批矩阵才完整。这些步骤未做自动化——凭据创建属于一次性变更，自动化的收益不抵扩大攻击面的风险。

## 6. 原样例风险点评与现包限制

| 样例做法 / 现包限制 | 问题 | 本方案修正 |
|---|---|---|
| MySQL 以 `root` 直连 | 模型幻觉或提示注入生成的写语句直接生效 | `lab_reader` 只读账号，仅两库 `SELECT` |
| 口令明文写在 `env` 且随配置文件流转 | 凭据随截图、聊天、仓库扩散 | 全部占位符，真实值经 `.runtime/` 密钥文件注入（目录已被 Git 忽略） |
| SSH 连接串集中写在 config 文件 | 等同凭据文件，缺少保管等级 | 连接文件只含跳板机一条，放 `.runtime/`，与 SSH 私钥同等级保管 |
| `npx` 在线拉包 | 供应链依赖 npm registry，包被投毒即入侵 | 版本全部钉住；首次拉取经控制机代理并在隔离实验室验证 |
| Windows `cmd /c` 包装、本机直连生产段 IP | 生产/测试边界模糊 | Linux 原生命令；使用独立实验网段，与任何生产网段零交集 |
| TDengine/RabbitMQ/ClickHouse 全量接入 | 与被测系统栈无关，扩大暴露面 | 不收录，模板只保留实验室实际存在的服务 |
| `ssh-ops` 现包可在跳板机执行任意命令 | 服务端无法强制只读 | **v1.7 修正**：1.9.2 实测支持每连接 `commandWhitelist` 正则（全匹配语义 `match[0] === command`），白名单模式下管道/重定向/命令替换等 shell 控制符一律拒绝——只读命令收敛已落到客户端之外（实测 `docker rm`/`rm -rf`/`shutdown` 被拒）；`upload`/`download` 两个文件传输工具不经命令白名单，仍靠客户端逐条确认兜底 |
| Langfuse 官方 MCP 读写工具默认全开 | 只接不限制会暴露写能力 | 客户端以 allowlist 只开放 `listObservations` 等只读工具；项目密钥本身不改写权限 |
| `alibabacloud.mcp-proxy` 文档示例用 `@latest` 拉包 | 供应链依赖 PyPI，与 `npx` 在线拉包同险 | 钉版 `0.2.17`（PyPI 有 18 个历史版本可回退，Apache-2.0，上游为阿里云官方仓库） |
| OpenAPI MCP 默认发现全量产品 API 与 `RunScript` 脚本工具 | 不收敛即形成绕过 `lab.sh` 价格闸门、自动释放与回执核对的第二控制通道 | `--allow-tools` 只留 CLI 调用工具；`--safety-policy` 只放行 `ecs:describe-*`；RAM 用户仅只读权限——三层收敛中两层在客户端之外强制 |
| 远程托管模式（OAuth，凭据托管在阿里云侧，Token 最长 1 年） | 本地不可配安全策略，与「真实值经 `.runtime/` 注入」纪律冲突 | 不接入，统一走本地代理模式 |
| 两个 façade 无现成实现 | 防止误启用 | `example.invalid` 占位包名，契约先行，状态见第 8 节 |

## 7. 回滚手册

- 通用兜底：四台 ECS 共享同一 `auto_release_time`，最坏情况到期自动清场，费用封顶在询价窗口内。
- L1：`.env` 保留旧值即可重放 `sync-agent`；单容器异常按 `remote/deploy-role.sh` 重建。
- L2：`watch-fuse.sh` 监测到熔断事件即 TERM 真实 k6 进程并校验退出；`real-smoke` 在 `lab.sh` 的退出陷阱里无条件把 Provider 恢复为 Mock；`recovery` 记录前后容器 ID 与退出码，不把模拟故障冒充真实恢复。
- L3：`down` 逐 run_id 核对回执，缺任何一张即中止销毁；Terraform 运行层与基础层分离，销毁只作用于四台 ECS 与临时盘；`up` 失败可依据远程状态重放。
- MCP 侧：`lab-ops` 工具本身无状态，触发失败等价于对应 `lab.sh` 子命令失败，回滚语义与命令行完全一致；数据面工具无副作用；`ssh-ops` 误操作被服务端 `commandWhitelist` 直接拒绝；`aliyun-cloud-readonly` 云侧无状态，异常时从客户端配置移除该条目即可（MCP 核心为账号级资源，删除配置不影响核心存续，回收核心走服务端删除接口），调用痕迹见 `.runtime/aliyun-mcp.log`。

## 8. 未验证项、待实现清单与泛化

- **待自研两个 façade**：`evidence-readonly`、`lab-ops`（建议以 MCP 官方 SDK 实现单进程 stdio 服务，随仓库迭代交付；交付前占位配置不得启用）。
- **`prometheus-mcp-server@1.0.1` 备选**：包为社区小项目（MIT，依赖仅 MCP SDK 与 axios）；备选 PyPI `prometheus-mcp@0.5.0`（含 Alertmanager 与基数检查，更新更活跃）暂不接入，出现维护断档时替换。
- **`prometheus-mcp-server@1.0.1` 云上已联调**（2026-09-25，经 `tunnel.sh` obs 通道）：`prom_targets` 返回 13/13 `up`，`prom_range` 以 `run_id` 过滤返回真实 k6 序列。联调修正两处契约：实际工具名为 `prom_query`/`prom_range`/`prom_discover`/`prom_metadata`/`prom_targets`（无告警/规则工具）；env 键为 `PROMETHEUS_URL`（非 `PROMETHEUS_BASE_URL`）。
- **Langfuse 官方 MCP 已联调（2026-09-25 云窗口）**：云侧 langfuse env 增加 `LANGFUSE_MCP_ALLOWED_HOSTS=127.0.0.1:3020,localhost:3020` 并重建容器后，隧道握手 200、`listObservations` 返回真实观测（修复已固化进 lab.sh 的 obs 部署追加行，重建窗口后仍生效）。实测工具面共 82 个且读写混合——客户端 allowlist 红线必须执行，只读子集建议：`listObservations`/`getObservation`/`getObservationFilterSchema`/`getObservationFilterValues`/`listPrompts`/`getPrompt`/`listScores`/`listDatasets`/`queryMetrics`/`getHealth`；异步上报按批次完整性仍未验。
- **`@teolin/mcp-local-mysql@3.3.9` 的 `query` 工具在 macOS 实测损坏**（`Cannot read properties of undefined (reading 'constructor')`，2026-09-25；3.3.9 已是上游最新版无修复）：`list_databases`/`list_tables`/`describe_table` 经隧道可用；任意 SQL 查询暂不可经 MCP——账号权限边界已按契约验证（`SELECT` 放行、`CREATE/INSERT/DROP` 全被拒），业务库任意查询暂用 `ssh-ops` 白名单外命令或人工取证，待评估替代包后重钉版。
- **`alibabacloud.mcp-proxy@0.2.17` 云账号实测结论（2026-09-25/26，全部实测固化）**：①只读 RAM 用户与静态 AK 有效——代理经 IMS 换发 Bearer Token 成功；②**MCP 核心已创建**：`CreateApiMcpServerCore`（OpenAPIExplorer 2024-11-30 产品族）建核心（`publicAccessType=public`，账号级资源、独立于 lab 窗口生命周期），专属端点已固化三处配置与模板；③**safety-policy 语法实测**：`ecs:describe-*=allow` 与 `Ecs Describe*`（带空格）均**不匹配**——服务端把操作渲染为「Ecs DescribeInstances」形态且空格破坏模式，**`*Describe*=allow,*=deny` 实测命中**；`StartInstance` 与跨产品 `ram ListUsers` 均被服务端以 `operation blocked by safety policy (rule: *)` 拒绝，`DescribeInstances` 正向返回四台实例；④文档端点 `api.aliyuncs.com/mcp` 实测 302 错误页弃用；⑤uvx 默认 Python 3.15 alpha 无 `cryptography` 预编译 wheel，配置须钉 `-p 3.13`；⑥发现模式（不传 `--server-url`）依赖 `ListApiMcpServerCores` 非空，核心未建时直接退出，故配置显式直连专属端点。上游项目无正式 Release，升级前逐版本核对（[仓库](https://github.com/aliyun/alibabacloud-api-mcp-server)、[PyPI](https://pypi.org/project/alibabacloud-mcp-proxy/)）。
- `@fangjunjie/ssh-mcp-server` 已钉版 `1.9.2`（2026-09-25 核验 npm latest）；连接文件 schema 未核验。
- `@teolin/mcp-local-mysql@3.3.9` 的可用性证据来自 Windows 样例，Linux/macOS 下未验证。
- MCP 客户端「逐工具调用确认」与「工具 allowlist」开关因客户端而异，接入前须核实；无法强制确认的客户端不得配置 `lab-ops`，无法限只读的客户端不得配置 `langfuse-readonly`。
- MySQL 只读账号与阿里云只读 RAM 用户为人工步骤，未接入 `lab.sh` 生命周期。
- **泛化**：数据面/控制面分离 + 审批映射的模式可平移到其他运维环境——把 `mysql-readonly` 换成对应中间件只读 MCP（如样例中的 Redis/ClickHouse），把 `lab.sh` 换成带审批的变更工单系统；「数据面只读、控制面单通道、写必确认」三条原则不变。
