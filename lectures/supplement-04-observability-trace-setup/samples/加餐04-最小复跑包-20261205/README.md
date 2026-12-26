# 加餐 04 最小复跑包（2026-12-05）

本目录是《加餐 04｜观测与轨迹环境搭建精华》的随课复跑包。目标不是复刻作者本机，而是让读者用同一套覆盖文件、专用实验库和告警夹具，走通一次“起栈 → 发 1 笔工单 → 四源回查 → 生成逐笔评测记录”的最小闭环。

> 边界先说清：本包在 2026-12-05 本机实跑基础上整理，**干净环境完整复跑仍未做**；包内不含作者的密钥、真实账单或原始业务数据。告警只做 `StageServiceDown` 一条仿真，13 条是静态规则数；Alertmanager 通知闭环未部署。1 笔 Mock 样本只验证采集与回查链路，不证明容量、质量或线上可用性。

## 一、前置条件、端口与工作目录

- Docker Desktop 或 Docker Engine + Compose v2（用到 `!override`，建议 Compose 2.24.4+）。
- Python 3.11+（阶段一案例当前在 3.13.2 上跑通）。
- 仓库根目录：`agent-perf-testing-30-lectures/`。以下命令默认都在仓库根目录执行。
- 公开仓库不收录原云端部署脚本与运维档案；本包在 `base/` 收录本地复跑所需的 Langfuse 与监控栈基础编排，下文统一用 `$PKG/base/...` 引用。
- 三套编排使用独立项目名：`jiacan04-lf`（Langfuse）、`jiacan04-mon`（监控栈）、`jiacan04-sut`（阶段一 agent）。每条命令都用 `-p` 显式指定，**不依赖 `COMPOSE_PROJECT_NAME` 环境变量**——环境变量优先级高于编排文件里的 `name`，会把被测应用和 ClickHouse 查询错误地挂到上一个项目。以下同一节的命令要在同一终端执行。
- 端口按 2026-12-05 本机映射列出；如果本机冲突，改本包 `.env` 与覆盖文件，不改仓库编排。

| 组件 | 默认 / 本机端口 | 说明 |
|---|---|---|
| Langfuse Web | 3000 / `13000` | 浏览器与 API |
| Langfuse Worker | 3030 / `3300` | 摄取队列消费者 |
| Langfuse Postgres | 5432 / `5432` | 只绑 `127.0.0.1` |
| Langfuse ClickHouse | 8123 / `8123`、9000 / `9000` | 只绑 `127.0.0.1` |
| Langfuse Redis | 6379 / `6379` | 只绑 `127.0.0.1` |
| Langfuse MinIO | 9090 / `9090`、9091 / `9091` | 媒体与事件缓冲 |
| Prometheus | 9190 / `9190` | 拉三阶段 `/metrics`，接收 k6 远程写 |
| Grafana | 3001 / `13001` | 看板 |
| Loki | 3100 / `13100` | 日志 |
| mysqld-exporter | 9104 / `9104` | 依赖层指标 |
| Grafana Alloy | 12345 / `12345` | 容器日志采集 |
| 阶段一 agent | 8000 / `8000` | 被测服务 |

（表名：**加餐 04 复跑端口与项目名表**）

```bash
CASE=case/customer-service-ticket-system
PKG=lectures/supplement-04-observability-trace-setup/samples/加餐04-最小复跑包-20261205
ALLOY=lectures/supplement-04-observability-trace-setup/samples/加餐04-Alloy配置-20261205.alloy
```

### Windows 与 Linux 命令差异

| 动作 | Windows PowerShell | Linux / macOS / Git Bash |
|---|---|---|
| 激活虚拟环境 | `.\.venv\Scripts\Activate.ps1` | `source .venv/bin/activate`；Windows 的 Git Bash 用 `source .venv/Scripts/activate` |
| 查看端口保留段 | `netsh interface ipv4 show excludedportrange protocol=tcp` | 不适用；用 `ss -ltnp` 查占用 |
| 计算文件 SHA-256 | `Get-FileHash <file> -Algorithm SHA256` | `sha256sum <file>` |

`host.docker.internal` 在 Docker Desktop 与 Docker Engine 20.10+ 的 `host-gateway` 下可用；更老的 Linux Docker 请把 agent 与 `langfuse-web` 接入同一外部网络，并把 `LANGFUSE_HOST` 改成 `http://langfuse-web:3000`。不要假设容器里的 `127.0.0.1` 能访问宿主机。

以下命令块按 Git Bash/POSIX 写；Windows 原生 PowerShell 的复跑核心等价如下（其余 `curl`/`docker` 命令可直接替换）：

```powershell
$ROOT = (git rev-parse --show-toplevel)
$CASE = "case/customer-service-ticket-system"
$PKG = "lectures/supplement-04-observability-trace-setup/samples/加餐04-最小复跑包-20261205"
Set-Location (Join-Path $ROOT "$CASE/app/single-agent")
$env:PYTHONUTF8 = "1"
$RUN_DIR = Join-Path $ROOT "$PKG/out/runs/$(Get-Date -Format yyyyMMdd_HHmmss)"
New-Item -ItemType Directory "$ROOT/$PKG/out/runs" -Force | Out-Null
try { New-Item -ItemType Directory $RUN_DIR -ErrorAction Stop | Out-Null }
catch { throw "同秒并发或历史目录存在，停止：$RUN_DIR" }
New-Item -ItemType Directory "$RUN_DIR/report" | Out-Null

$before = Invoke-RestMethod http://127.0.0.1:8000/version
$before | ConvertTo-Json -Depth 10 | Set-Content "$RUN_DIR/version-before.json" -Encoding utf8
python -m tests.performance.benchmark --samples 1 `
  --server http://127.0.0.1:8000 --slo-ms 15000 --outdir "$RUN_DIR/report"
if ($LASTEXITCODE -ne 0) { throw "benchmark 退出码非 0，停止，不复用旧报告" }
$after = Invoke-RestMethod http://127.0.0.1:8000/version
$after | ConvertTo-Json -Depth 10 | Set-Content "$RUN_DIR/version-after.json" -Encoding utf8
if ($before.fingerprint -ne $after.fingerprint) { throw "发单前后版本指纹不一致" }

$reports = @(Get-ChildItem "$RUN_DIR/report" -Filter *.json)
if ($reports.Count -ne 1) { throw "报告数不是 1：$($reports.Count)" }
$REPORT = $reports[0].FullName
$RUN_ID = python -c "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); r=d['businesses'][0]['run_id']; sys.exit('run_id 为空') if not r else print(r)" $REPORT
if ($LASTEXITCODE -ne 0 -or -not $RUN_ID) { throw "run_id 读取失败" }
$DATASET_SHA = (Get-FileHash (Join-Path $ROOT "$CASE/testing/test-data/tickets.json") -Algorithm SHA256).Hash.ToLower()
$REMOTE_SHA = $before.file_hashes.'test-data/tickets.json'
if ($REMOTE_SHA -ne $DATASET_SHA) { throw "数据集哈希不一致：local=$DATASET_SHA remote=$REMOTE_SHA" }
Write-Output "$RUN_DIR $REPORT $RUN_ID $DATASET_SHA"
```

## 二、起 Langfuse 并播种

### 2.1 仅首次初始化：创建 `.env`（已有 `.env` 不要覆盖）

```bash
set -euo pipefail
PKG=lectures/supplement-04-observability-trace-setup/samples/加餐04-最小复跑包-20261205
if [ -f "$PKG/langfuse/.env" ]; then
  echo "已有 $PKG/langfuse/.env，保留原凭据；跳过生成"
else
  cp "$PKG/langfuse/env.example" "$PKG/langfuse/.env"
  python -c "import secrets; print('pk-lf-local-'+secrets.token_hex(16)); print('sk-lf-local-'+secrets.token_hex(24))"
  echo "把两行 key 和 LANGFUSE_INIT_USER_PASSWORD 填进 .env 后继续"
fi
```

把生成的两行分别填进 `$PKG/langfuse/.env` 的 `LANGFUSE_INIT_PROJECT_PUBLIC_KEY` 与 `LANGFUSE_INIT_PROJECT_SECRET_KEY`，再设一个 `LANGFUSE_INIT_USER_PASSWORD`。`.env` 已在 `.gitignore` 内，不要提交。

Linux 原生 Docker 要注意：应用容器经 `host.docker.internal`（映射到宿主网关）访问 Langfuse，而 `env.example` 默认把 `LANGFUSE_BIND_IP` 与 `LANGFUSE_MEDIA_BIND_IP` 设为 `127.0.0.1`，网关访问不到。Linux 上把这两项改为 `0.0.0.0`，并用防火墙限制来源；Windows/macOS Docker Desktop 保持 `127.0.0.1` 即可。

### 2.2 每次起服务

```bash
CASE=case/customer-service-ticket-system
PKG=lectures/supplement-04-observability-trace-setup/samples/加餐04-最小复跑包-20261205
docker compose -p jiacan04-lf --env-file "$PKG/langfuse/.env" \
  -f "$PKG/base/langfuse/docker-compose.yml" \
  -f "$PKG/compose/compose.langfuse.override.yml" up -d
```

等六个容器就绪（`docker compose -p jiacan04-lf ... ps`）。

### 2.3 仅首次播种：无卷的新环境执行一次

保留数据卷的复跑**跳过本节**，直接沿用原 `.env` 的 pk/sk；已有卷重复播种会主键冲突。播种前必须在同一终端显式加载 `.env` 并检查三项非空：

**本节 `-f - < ...` 是 Bash 输入重定向，首次播种请在 Git Bash/POSIX 执行。** PowerShell 不支持 `<` 重定向，不要直接粘贴本段；PowerShell 用户可改用管道形式 `Get-Content ... | docker compose ... psql ... -f -`，本包未将 PowerShell 管道形式列为已验证命令。

```bash
set -euo pipefail
PKG=lectures/supplement-04-observability-trace-setup/samples/加餐04-最小复跑包-20261205
CASE=case/customer-service-ticket-system
set -a; . "$PKG/langfuse/.env"; set +a
: "${LANGFUSE_INIT_PROJECT_PUBLIC_KEY:?缺少 LANGFUSE_INIT_PROJECT_PUBLIC_KEY}"
: "${LANGFUSE_INIT_PROJECT_SECRET_KEY:?缺少 LANGFUSE_INIT_PROJECT_SECRET_KEY}"
: "${LANGFUSE_INIT_USER_PASSWORD:?缺少 LANGFUSE_INIT_USER_PASSWORD}"

docker compose -p jiacan04-lf --env-file "$PKG/langfuse/.env" \
  -f "$PKG/base/langfuse/docker-compose.yml" \
  -f "$PKG/compose/compose.langfuse.override.yml" \
  exec -T postgres psql -U postgres -d postgres -v ON_ERROR_STOP=1 \
  -v public_key="$LANGFUSE_INIT_PROJECT_PUBLIC_KEY" \
  -v secret_key="$LANGFUSE_INIT_PROJECT_SECRET_KEY" \
  -v admin_password="$LANGFUSE_INIT_USER_PASSWORD" \
  -f - < "$PKG/langfuse/seed-langfuse.sql"
```

播种 SQL 使用固定主键，**只用于首次初始化**；需要重来就 `docker compose -p jiacan04-lf ... down -v` 清卷后再播种，或先备份卷。核对四表各 1 条：

```bash
docker compose -p jiacan04-lf --env-file "$PKG/langfuse/.env" \
  -f "$PKG/base/langfuse/docker-compose.yml" \
  -f "$PKG/compose/compose.langfuse.override.yml" \
  exec -T postgres psql -U postgres -d postgres -tAc \
  "select 'organizations',count(*) from organizations union all select 'users',count(*) from users union all select 'projects',count(*) from projects union all select 'api_keys',count(*) from api_keys;"
```

健康接口应返回版本 `4.45.1`：

```bash
curl -s http://127.0.0.1:13000/api/public/health
```

## 三、起监控栈 + Alloy

```bash
export ALLOY_CONFIG="$PWD/$ALLOY"

docker compose -p jiacan04-mon \
  -f "$PKG/base/monitoring/docker-compose.yml" \
  -f "$PKG/compose/compose.monitoring.override.yml" up -d
```

`ALLOY_CONFIG` 必须是绝对路径；覆盖文件用它挂载随课 Alloy 配置。`promtail` 已加 `legacy-promtail` profile，默认不启动。

```bash
curl -s http://127.0.0.1:12345/-/ready
curl -s http://127.0.0.1:13100/ready
curl -s http://127.0.0.1:9190/api/v1/targets
```

Alloy 需要读 `/var/run/docker.sock`；`:ro` 只限制文件系统写入，不限制 Docker API 写操作。生产环境不要把这当成权限边界，应换只读代理或受限套接字。同机多个 Compose 项目时，再按 `compose_project` 标签过滤。

## 四、初始化专用实验库并起 agent 容器

先准备 Python 依赖；**不要先跑共享数据生成脚本**。`testing/test-data/generate.py` 会重写共享数据文件，已有基准数据时默认跳过。只有确认 `testing/test-data/tickets.json` 缺失时，才单独执行并记录哈希变化。

```bash
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT/$CASE/app/single-agent"

python -m venv .venv
. .venv/bin/activate            # Linux/macOS；Windows PowerShell: & .\.venv\Scripts\Activate.ps1
# Windows Git Bash 用: source .venv/Scripts/activate
pip install -r requirements.txt
```

用专用实验库初始化，显式指定路径；脚本会拒绝文件名不含 `jiacan04-experiment` 的库。三表都有数据才复用；缺表、只部分有数据或读取异常（锁定/损坏）都会停止，不把异常当空库。需要重建时加 `--force`，脚本会先把旧库改名备份：

```bash
python "$ROOT/$PKG/tools/init_experiment_db.py" \
  --app "$ROOT/$CASE/app/single-agent" \
  --db "$ROOT/$CASE/app/single-agent/data/jiacan04-experiment.db"
```

然后起 agent 容器（启动命令用 `-p jiacan04-sut`；compose 文件顶部也声明了 `name`，但环境变量可能覆盖，故以 `-p` 为准，默认挂专用实验库）：

```bash
set -a; . "$ROOT/$PKG/langfuse/.env"; set +a
mkdir -p "$ROOT/$PKG/out"
docker compose -p jiacan04-sut -f "$ROOT/$PKG/compose/compose.agent.yml" up -d --build

# 容器到宿主的 Langfuse 连通性：Linux 需先把 LANGFUSE_BIND_IP 改为 0.0.0.0
docker compose -p jiacan04-sut -f "$ROOT/$PKG/compose/compose.agent.yml" \
  exec -T agent python -c \
  "import urllib.request; print(urllib.request.urlopen('http://host.docker.internal:13000/api/public/health', timeout=5).status)"

curl -s http://127.0.0.1:8000/version > "$ROOT/$PKG/out/version-smoke.json"
python -c "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); print(d.get('provider'), d.get('langfuse_enabled'), d.get('fingerprint'))" "$ROOT/$PKG/out/version-smoke.json"
```

`/version` 应看到 `provider=mock`、`langfuse_enabled=true` 和本轮代码/数据指纹。构建上下文是案例根目录，首次构建会拉 Python 基础镜像并装依赖。

## 五、发 1 笔并做四源回查

每轮使用独立输出目录；不要用 `ls -t reports/run_*.json` 猜最新报告，历史报告或并发任务会串轮。

```bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
CASE=case/customer-service-ticket-system
PKG=lectures/supplement-04-observability-trace-setup/samples/加餐04-最小复跑包-20261205
cd "$ROOT/$CASE/app/single-agent"
RUN_DIR="$ROOT/$PKG/out/runs/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$ROOT/$PKG/out/runs"
mkdir "$RUN_DIR" || { echo "同秒并发或重复运行，目录已存在，停止"; exit 1; }
mkdir "$RUN_DIR/report"

curl -s http://127.0.0.1:8000/version > "$RUN_DIR/version-before.json"
python -m tests.performance.benchmark --samples 1 \
  --server http://127.0.0.1:8000 --slo-ms 15000 \
  --outdir "$RUN_DIR/report"
curl -s http://127.0.0.1:8000/version > "$RUN_DIR/version-after.json"

test "$(ls "$RUN_DIR/report"/*.json | wc -l)" -eq 1
REPORT=$(ls "$RUN_DIR/report"/*.json)
python -c "import json,sys; a=json.load(open(sys.argv[1],encoding='utf-8')); b=json.load(open(sys.argv[2],encoding='utf-8')); sys.exit('发单前后指纹漂移') if a['fingerprint'] != b['fingerprint'] else print('fingerprint', a['fingerprint'])" "$RUN_DIR/version-before.json" "$RUN_DIR/version-after.json"
RUN_ID=$(python -c "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); r=d['businesses'][0]['run_id']; sys.exit('run_id 为空') if not r else print(r)" "$REPORT")
python -c "import hashlib,json,sys; v=json.load(open(sys.argv[1],encoding='utf-8')); local=hashlib.sha256(open(sys.argv[2],'rb').read()).hexdigest(); remote=(v.get('file_hashes') or {}).get('test-data/tickets.json'); sys.exit(f'数据集哈希不一致: local={local} remote={remote}') if remote != local else print('dataset_sha256', local)" "$RUN_DIR/version-before.json" "$ROOT/$CASE/testing/test-data/tickets.json"
echo "$RUN_DIR" "$REPORT" "$RUN_ID"
```

### 1. Loki：按 run_id 查终态日志

实跑原查询用 `now-600s` 的 `start/end` 纳秒窗口；推荐复跑用 `since=1h`。两种都保留，不把推荐查询写成实跑原查询。

```bash
NOW_NS=$(python -c "import time; print(int(time.time()*1e9))")
START_NS=$((NOW_NS-600000000000))
curl -sG http://127.0.0.1:13100/loki/api/v1/query_range \
  --data-urlencode "query={job=\"agent\"} |= \"$RUN_ID\"" \
  --data-urlencode "start=$START_NS" --data-urlencode "end=$NOW_NS" \
  --data-urlencode "limit=30"

# 推荐复跑：相对时长放 since
curl -sG http://127.0.0.1:13100/loki/api/v1/query_range \
  --data-urlencode "query={job=\"agent\"} |= \"$RUN_ID\"" \
  --data-urlencode "since=1h" --data-urlencode "limit=30"
```

相对时长放 `since`；`start=1h` 会 400。绝对时间可用 RFC3339 或纳秒时间戳。

### 2. Prometheus：同窗旁证

实跑原查询没有任务过滤；推荐复跑加 `job` 过滤。两者分开记，不把推荐查询写成实跑条件。

```bash
# 实跑原查询
curl -sG http://127.0.0.1:9190/api/v1/query \
  --data-urlencode 'query=agent_run_terminal_total'

# 推荐复跑
curl -sG http://127.0.0.1:9190/api/v1/query \
  --data-urlencode 'query=agent_run_terminal_total{job="single-agent"}'
```

这条序列没有逐笔 `run_id`/`task_id` 标签；查询时点累计值 `1` 只能证明该 series 当前累计为 1，不能证明窗口内完成 1 次，也不能证明就是你刚发的那一笔。要证明增量，取同一窗口前后两次样本核对；`increase` 会处理计数器重置并向窗口边界延伸估算，不是两次采样的精确差值。逐笔关联仍走日志与轨迹，**不要给服务端补逐笔标签**。

### 3. Langfuse：按 Trace 主键查旧表

```bash
docker compose -p jiacan04-lf --env-file "$ROOT/$PKG/langfuse/.env" \
  -f "$ROOT/$PKG/base/langfuse/docker-compose.yml" \
  -f "$ROOT/$PKG/compose/compose.langfuse.override.yml" \
  exec -T clickhouse clickhouse-client --user clickhouse --password clickhouse \
  -q "SELECT count() FROM traces WHERE id='$RUN_ID'"

docker compose -p jiacan04-lf --env-file "$ROOT/$PKG/langfuse/.env" \
  -f "$ROOT/$PKG/base/langfuse/docker-compose.yml" \
  -f "$ROOT/$PKG/compose/compose.langfuse.override.yml" \
  exec -T clickhouse clickhouse-client --user clickhouse --password clickhouse \
  -q "SELECT name, type FROM observations WHERE trace_id='$RUN_ID' ORDER BY start_time"

# 先确认原生表实际列名，再查父链字段；API 字段名不保证等同 ClickHouse 列名
docker compose -p jiacan04-lf --env-file "$ROOT/$PKG/langfuse/.env" \
  -f "$ROOT/$PKG/base/langfuse/docker-compose.yml" \
  -f "$ROOT/$PKG/compose/compose.langfuse.override.yml" \
  exec -T clickhouse clickhouse-client --user clickhouse --password clickhouse \
  -q "DESCRIBE TABLE observations"

docker compose -p jiacan04-lf --env-file "$ROOT/$PKG/langfuse/.env" \
  -f "$ROOT/$PKG/base/langfuse/docker-compose.yml" \
  -f "$ROOT/$PKG/compose/compose.langfuse.override.yml" \
  exec -T clickhouse clickhouse-client --user clickhouse --password clickhouse \
  -q "SELECT name, type, parent_observation_id FROM observations WHERE trace_id='$RUN_ID' ORDER BY start_time"

docker compose -p jiacan04-lf --env-file "$ROOT/$PKG/langfuse/.env" \
  -f "$ROOT/$PKG/base/langfuse/docker-compose.yml" \
  -f "$ROOT/$PKG/compose/compose.langfuse.override.yml" \
  exec -T clickhouse clickhouse-client --user clickhouse --password clickhouse \
  -q "SELECT count() FROM events_core"
```

如果 `CLICKHOUSE_PASSWORD` 已改，按 `.env` 实际值替换。`events_core` 只查一次不能断言“永不写入”，它是兼容摄入管道的下游投影，查询时点要记录。父链列名以 `DESCRIBE TABLE observations` 的结果为准；`parent_observation_id` 若为空并不等于未双写，需同时核对 API 回包的 `parentObservationId`/`parentSpanId`。

### 4. 判定与逐笔评测记录

```bash
python "$ROOT/$PKG/tools/build_evaluation_record.py" \
  --report "$REPORT" \
  --dataset ../../testing/test-data/tickets.json \
  --fingerprint "$(python -c 'import json,sys; print(json.load(open(sys.argv[1],encoding="utf-8"))["fingerprint"])' "$RUN_DIR/version-after.json")" \
  --out "$RUN_DIR/evaluation-record.json"
```

输出是一笔 `EvaluationRecord`：`task_completion` 取四级判定 AND；`qualified` 另含时延与安全；`safety` 优先取 `metrics.guardrail` 的逐笔结果，只有缺明细时才为 `null`。`null` 不是 0 违规。`run_id`/`task_id` 缺失或不符合受控标识格式时脚本拒绝生成。

## 六、告警夹具静态/仿真双验

```bash
set -euo pipefail
export MSYS_NO_PATHCONV=1  # Git Bash 必须：否则 /rules 与 /bin/promtool 会被改写成 Windows 路径
ROOT="$(git rev-parse --show-toplevel)"
CASE=case/customer-service-ticket-system
RULES="$ROOT/$PKG/base/monitoring/prometheus/rules"
IMAGE=registry.cn-beijing.aliyuncs.com/csagent-pt/prometheus:v3.5.0

docker run --rm -v "$RULES:/rules:ro" -w /rules --entrypoint /bin/promtool \
  "$IMAGE" check rules agent-alerts.yml

docker run --rm -v "$RULES:/rules:ro" -w /rules --entrypoint /bin/promtool \
  "$IMAGE" test rules alert-test.yml
```

预期第一条输出 `SUCCESS: 13 rules found`，第二条 `SUCCESS`。夹具只覆盖 `StageServiceDown`：1 分钟断言空（尚未 firing）、3 分钟断言 firing。`promtool` 的 `alert_rule_test` 只断言 firing，**pending 状态无法由它直接断言**；要证明“已进入 pending 但未 firing”，需在运行时查规则的 `state` 或 `/api/v1/rules` 并留取时间点。其余 12 条没有逐条仿真。

PowerShell 等价（`$ROOT`、`$CASE` 先用前文的完整路径初始化；`$RULES` 用绝对路径挂载，避免把 `$PWD` 的 PowerShell 对象直接塞进 `-v`）：

```powershell
$ROOT = (git rev-parse --show-toplevel)
$CASE = "case/customer-service-ticket-system"
$RULES = Join-Path $ROOT "$PKG/base/monitoring/prometheus/rules"
$IMAGE = "registry.cn-beijing.aliyuncs.com/csagent-pt/prometheus:v3.5.0"
docker run --rm -v "${RULES}:/rules:ro" -w /rules --entrypoint /bin/promtool $IMAGE check rules agent-alerts.yml
docker run --rm -v "${RULES}:/rules:ro" -w /rules --entrypoint /bin/promtool $IMAGE test rules alert-test.yml
```

## 七、预期结果

| 检查点 | 预期 | 不符时先查 |
|---|---|---|
| `/version` | `provider=mock`、`langfuse_enabled=true` | 容器 env、`.env` 是否 source、`LANGFUSE_HOST` 是否可达 |
| Langfuse 健康 | `/api/public/health` 返回 `4.45.1` | 六容器是否 Up、端口是否落在 Windows 保留段 |
| 四表播种 | organizations/users/projects/api_keys 各 1 | `seed-langfuse.sql` 是否用 `-v` 传了三项、psql 是否报列不存在 |
| 轨迹 | `traces=1`、`observations=6` | `LANGFUSE_MIGRATION_V4_WRITE_MODE=dual` 是否同时进 web 与 worker、207 是否有逐条拒收 |
| 父链 | 保存 `parentObservationId`/`parentSpanId`；未保存写 `NOT_VERIFIED` | 导出器是否保留子步骤标识、查询是否按 `trace_id` 取全 |
| 原生表 | 记录实际读数与查询时点；`0` 不是通过条件 | dual 的兼容路径与投影时点；不要按 0 断言通道坏了 |
| Loki | 1 流 / 1 行终态 JSON | Alloy `/-/ready`、`job=agent`、compose 项目名、等 18 秒 |
| Prometheus | `agent_run_terminal_total` 有 completed 序列 | target `up`、`job=single-agent`、服务是否刚重启过 |
| 评测记录 | `rule_version=eval-rules-v2`、`task_completion=true`、`qualified=true`、`safety=true` | 报告是否单笔、`levels`/`quality`/`metrics.guardrail` 是否齐全 |
| 发单前后 | `/version` 指纹一致、唯一报告、`run_id` 非空 | 是否有历史报告混入、容器是否被重建、数据文件是否被改写 |

（表名：**加餐 04 最小复跑验收表**）

`5.006` 元是 Mock 单笔估算成本（`2.0` 元/千 token），不是账单；1 笔样本只验证采集与回查链路。

## 八、无 Docker 的离线对账

Docker 不可用、镜像拉不到或端口冲突时，不要硬跑。用两份已脱敏的随课样件做离线对账，并明确写“未在本机复跑”：

- `../加餐04-本地端到端回查样例-20261205.json`
- `../加餐04-同笔评测记录-20261205.json`

对账顺序：先读判定记录的 `task_id`/`run_id`，再看 Loki 查询条件与终态行，随后核对 Langfuse 的 `traces`/`observations` 计数与查询时点，最后把 Prometheus 读数标成“同窗旁证”。缺少父链、MCP 回包、指标前后差值时，结论只能是 `PARTIAL` 或 `NOT_VERIFIED`。

### 读者模板

- [单笔跨源回查记录表](../加餐04-单笔跨源回查记录表-20261213.md)
- [观测环境验收清单](../加餐04-观测环境验收清单-20261213.md)
- [异常评测样例集](../加餐04-异常评测样例集-20261213.json)

## 九、收尾与未验证边界

```bash
cd "$ROOT"

docker compose -p jiacan04-sut -f "$PKG/compose/compose.agent.yml" down

docker compose -p jiacan04-mon \
  -f "$PKG/base/monitoring/docker-compose.yml" \
  -f "$PKG/compose/compose.monitoring.override.yml" down

docker compose -p jiacan04-lf --env-file "$PKG/langfuse/.env" \
  -f "$PKG/base/langfuse/docker-compose.yml" \
  -f "$PKG/compose/compose.langfuse.override.yml" down
```

不带 `-v`，保留 Langfuse 与监控卷，便于二次核对。收尾后核对 8000/9190/12345/13000/13001/13100/3300/5432/6379/8123/9000/9090/9091/9104 已释放。

本包未覆盖、不要在交付里写成已验证的项：

- 干净环境完整复跑，以及保留数据卷后的重复运行；
- 非根父链字段与真实 MCP `listObservations` 回包；
- 同一窗口的指标前后增量；
- Alertmanager 通知闭环与 pending 状态的运行时断言；
- 观测开启前后的资源自耗对照；
- 阶段二/三在本机的观测上报（本包只验阶段一）。

告警 13 条是静态规则数，不是 13 条仿真覆盖；`StageServiceDown` 之外的 12 条仍待逐条夹具。k6 内置 Prometheus remote write 从 v2.4.0 起弃用，本包用 benchmark 发单笔，不涉及该输出；历史 k6 轮需保留 `K6_PROMETHEUS_RW_STALE_MARKERS=true`，新项目优先评估 OTel 输出。
