# 加餐 05 随课速查卡：离线复核、MCP 边界与人工闸门

> 用法：正文已收齐核心复核命令、源码节选、六件 MCP 主表与七项迁移清单；本卡作为随课工具明细卡，保留十件入库文件详表、环境变量与踩坑细则、六类高危改造对照、六类对抗校验细则、四类脚本审查错误与历史对照轮次编号。表中数值与边界来自正文引用的源码、归档和实测；标记未验证的，不当作已验通。

## 一、离线复核：命令、退出码与入库文件

进入共用脱敏教学包目录后执行，三个对照案例只在内存中构造异常，不改写磁盘文件：

| 对照案例 | 命令 | 预期退出码 | 判定 |
|---|---|---:|---|
| 证据齐备 | `python verify_teaching_pack.py` | `0` | `PASS` |
| 混入其他轮次 | `python verify_teaching_pack.py --case mixed-run` | `2` | `FAIL`（阻断） |
| 缺少原始证据 | `python verify_teaching_pack.py --case missing-evidence` | `3` | `NOT_VERIFIED` |

Git Bash 或 POSIX 终端在命令后接 `; echo $?` 看退出码；Windows PowerShell 用 `; $LASTEXITCODE`。这里 `3` 是判定“未验证”，不是脚本运行崩溃。

手上有完整案例仓库时，在案例根目录补跑原始证据包与交接包校验。`pt_handoff_check.py` 要显式传入 `--root .`：

```bash
python testing/k6-suite/orchestrator/verify-evidence.py testing/evidence/124031-20261014-v12-real1-b0
python testing/performance-test/tools/pt_handoff_check.py testing/performance-test/reports/窗口包-20261014-v12-real1-b0.json --root .
```

实跑基线：前者 `checks=48 failures=0`，后者 `[PASS]`。

同口径回归复刻对照轮次（正文第二节样表来源）：2026-10-11 模拟模型复刻第 2 轮次 `20261011-v11-formal2-c1` 与 2026-10-12 复刻第 3 轮次 `20261012-v11-formal3-c1`（均为 v1.1 数据口径、经云端统一网关、权威逐级判定取自 `levels-authoritative.json`）。

`package-evidence.py` 的入库包不是运行目录的简单压缩包。逐件对应如下：

| 入库文件 | 来源或作用 | 引用时注意 |
|---|---|---|
| `samples-head.ndjson` | 从原始逐笔采样原样截取前 200 行（公开基准数据） | 不是全量样本，不能靠它逐笔重算合格率 |
| `manifest.json` | 运行清单副本 | 核对运行身份、阈值、链路与数据版本 |
| `hashes.sha256` | 运行目录产物的哈希副本 | 不覆盖包内文件，运行目录留存时使用 |
| `run.json` | 由 `summary/run.json` 平铺落位 | 三态门禁以这里的原值为准 |
| `levels.json` | C1 逐级容量摘要，k6 侧预判定文件 | `gate` 有占位值，不是最终判定 |
| `levels-authoritative.json` | 聚合器复核后的权威逐级判定 | 引用容量门禁时以这一件为准 |
| `aggregation.md` | 工具版本、入口与聚合口径 | 与 `run.json` 的契约版本对照 |
| `failure-sample.md` | 失败或未验证样本；PASS 时给夹具指引 | 不能把夹具写成真实失败 |
| `NAVIGATION.md` | 入库包导航与各文件证明的内容 | 也是识别入库包目录形态的标志 |
| `evidence.sha256` | 包级哈希封条，覆盖包内其他文件 | 真正校验包内文件的是它 |

### 核心源码短样件：证据组为什么排在阈值前面

```python
# 节选自 verify-run.py；reasons 在前文由缺证、错窗、熔断等追加
verdict = None
if not reasons:                                  # 证据组为空，才比较阈值
    qualified_rate = board.get("qualifiedRate")
    error_rate = board.get("errorRate")
    e2e_p90 = board.get("e2eP90")
    slo_ms = context.get("sloMs")
    values = [qualified_rate, error_rate, e2e_p90, slo_ms]
    if any(v is None for v in values):
        reasons.append("INSUFFICIENT_SAMPLES")    # 缺样本仍归证据组
    else:
        if float(qualified_rate) < QUALIFIED_RATE_MIN:
            reasons.append(R_QUALIFIED_BELOW)     # 从这里开始才是阈值组
        if float(error_rate) > ERROR_RATE_MAX:
            reasons.append(R_ERROR_ABOVE)
        if float(e2e_p90) > float(slo_ms):
            reasons.append(R_E2E_EXCEEDED)
if reasons:
    verdict = "NOT_VERIFIED" if any(
        r in (R_MISSING_MANIFEST, R_MISSING_SAFETY_EVIDENCE, R_WINDOW_MISMATCH, R_FUSED,
              "INSUFFICIENT_SAMPLES") for r in reasons) else "FAIL"
else:
    verdict = "PASS"
```

### 核心源码短样件：入库封条与两份容量件

```python
# 节选自 package-evidence.py；省略辅助函数与导航生成
def head_samples(src, dst, limit=SAMPLE_HEAD_LINES):
    count = 0
    with open(src, encoding="utf-8") as src_fh, open(dst, "w", encoding="utf-8") as dst_fh:
        for line in src_fh:
            if count >= limit:
                break                       # 到 200 行就停
            dst_fh.write(line)              # 原样写入公开基准样本
            count += 1
    return count

copy(os.path.join(run_dir, "manifest.json"), "manifest.json")    # 运行清单副本
copy(os.path.join(run_dir, "hashes.sha256"), "hashes.sha256")     # 运行目录哈希副本
copy(run_json_path, "run.json")                                   # summary/run.json 平铺落位
copy(os.path.join(run_dir, "raw", "k6-levels.json"), "levels.json")  # k6 预判定件
copy(os.path.join(run_dir, "summary", "levels.json"), "levels-authoritative.json")  # 权威件
# 脚本末尾再按 evidence_dir 内实际文件写出包级封条 evidence.sha256
```

三态原因码分两组看：证据缺、样本不足、时间窗错配或熔断归入 `NOT_VERIFIED`；只有证据齐备时才比较合格率、错误率与 E2E 阈值，越线归入 `FAIL`。两组都不计入安全约束后的 Goodput。`increase()` 会补偿已观测到的 Counter 重置，也会向窗口边界延伸估算；要精确计数就回源逐笔判定记录，或在未重启时比较窗起止瞬时值并分段核算。

## 二、六件只读 MCP 工具：强制层与实测边界

| MCP 工具 | 实现与固定版本号 | 只读强制层 | 已核实边界与踩坑 |
|---|---|---|---|
| `prometheus-cloud-readonly` | 社区包 `prometheus-mcp-server@1.0.1` | 工具面只读 | 云端 13/13 目标 `up`；环境变量必须用 `PROMETHEUS_URL`；无告警规则工具 |
| `loki-readonly` | 仓库自研 `loki-readonly/server.py` | 全只读 GET + 路径与标签白名单 | 默认每次 100 行、上限 5000 行、输出上限 400,000 字符、HTTP 超时 30 秒；保留 7 天 |
| `langfuse-cloud-readonly` | 官方内置端点 `/api/public/mcp` | 案例用客户端 allowlist 限只读子集，复用项目读写密钥 | 云侧须配 `LANGFUSE_MCP_ALLOWED_HOSTS`；2026-09-25 云端实测 82 个工具、本机 4.45.1 实测 83 个，均为读写混合；异步上报按批次完整性未验 |
| `mysql-readonly` | 社区包 `@teolin/mcp-local-mysql@3.3.9` | 数据库 `lab_reader` 只读账号 | 仅两库 `SELECT` 正反双验通过；`query` 工具在 macOS 实测异常损坏，任意 SQL 需换通道 |
| `ssh-ops` | 社区包 `@fangjunjie/ssh-mcp-server@1.9.2` | 服务端 `commandWhitelist` 全匹配 | 管道、重定向与写命令被拦；`upload`/`download` 不走白名单，靠客户端逐条确认兜底 |
| `aliyun-cloud-readonly` | 官方代理 `alibabacloud.mcp-proxy@0.2.17` | 代理 `--safety-policy` + RAM 只读用户 | 须固定 Python 3.13；`*Describe*=allow,*=deny` 实测命中；正向查实例、反向拒写已验通 |

`evidence-readonly` 与 `lab-ops` 仍是使用 `example.invalid` 占位包名的设计稿，真实实现前不可启用。

### 从原样例迁移时的六类高危做法

| 原样例做法 | 风险 | 本案例的修改方案 |
|---|---|---|
| MySQL 用 `root` 直连 | 模型幻觉或提示注入生成的写语句直接生效 | `lab_reader` 只读账号，仅两库 `SELECT` |
| 口令明文写进配置模板 | 凭据随截图、聊天或提交历史扩散 | 模板只留占位符，真实凭据从被忽略的 `.runtime/` 注入 |
| SSH 连接串与私钥混放 | 多机入口暴露，保管分级缺失 | 只保留控制机跳板一条连接，私钥单独隔离 |
| `npx` 或 `@latest` 在线拉包 | 上游变更或投毒引起行为漂移 | 固定版本，不在压测窗口临时升级 |
| 接入无关中间件与远程 OAuth | 攻击面扩大，凭据托管与本地策略冲突 | 只接本案实际组件，走本地代理与策略收敛 |
| 放开全量云 OpenAPI 与脚本执行 | 形成绕过 `lab.sh` 的第二控制通道 | `--allow-tools` + `--safety-policy` + 只读 RAM 三层收敛 |

### 生产环境还要补的三道防线

1. **数据防泄露**：日志、工单和追踪字段先做白名单脱敏；未脱敏客户数据、原始凭据和可能含提示注入的原文不进模型。
2. **防打爆与限流**：限制查询范围、步长、超时与返回量。`loki-readonly` 的 100/5000 行、400,000 字符与 30 秒上限可作起点；其他数据源也要设同类边界。
3. **审计留痕**：当前集中审计尚未闭环，客户端会话记录不能当成完整审计；查询者、时间、数据范围和查询参数需要集中留痕。

工具描述里的 `readOnlyHint` 是自报提示，不是授权。权限的强制点要落在数据库账号、服务端白名单、代理策略与 RAM 上。

### 取舍与替代路线

- **Grafana**：本案例不配 Grafana MCP、不签服务账号 Token；团队若需要一个入口查 Prometheus、Loki、告警和看板，可评估官方维护的 `mcp-grafana` 只读模式，核对版本、只读凭据与作用域后再接入。
- **k6**：不接入触发类 MCP，正式压测仍走 `lab.sh` 单通道，避免绕过价格闸门、独立 `run_id`、双路监控与证据封装。
- **Langfuse**：官方 2026-10-16 的项目 API Key 权限更新提供 Viewer 只读权限；本案例 4.45.1 是否支持、如何迁移尚未实测，现状仍是项目读写密钥加客户端 allowlist。

### 只读 MCP 不可用时的降级顺序

1. 查隧道与目标状态，改用原厂 CLI 或直连只读 API 取数，并自行留痕。
2. 在线源超时、过期或仍不可用时，退回离线证据包，用 `verify-evidence.py` 复核。
3. 缺哪一层就记哪一层 `NOT_VERIFIED`，不能用降级之名补造证据。

## 三、交接、对抗校验与人工闸门

### 协作进度与运行门禁分开

- `handoff_status` 只取 `ready` / `blocked` / `needs_review`，描述协作材料是否齐备；状态流转产出新 `packet_id`，不覆盖旧包。
- 运行门禁的 `PASS` / `FAIL` / `NOT_VERIFIED` 只取 `summary/run.json` 原值。`ready` 不等于运行通过，`NOT_VERIFIED` 也不能靠材料齐全改成 `PASS`。
- 三类索引：`PreparationPacket` 锁定需求、场景数据绑定、源文件双口径哈希与脚本自测；`WindowPacket` 按单 `run_id` 独立建包；`CloseoutPacket` 汇总 RESAR 进度、缺陷候选与报告草稿。

### `pt_handoff_check.py` 的六类对抗校验

1. **入库包防篡改与目录分型**：含 `NAVIGATION.md` 的入库包逐件双口径实算 `evidence.sha256`（兼容 LF 与 Windows 检出字节差）；未归档运行目录强制 `hashes.sha256`。
2. **单个异常轮次连带拦截收尾包**：递归重验 `run_set_refs` 引用的窗口包，任一窗口哈希损坏或身份不符即阻断整份收尾包。
3. **三方全覆盖与去重**：报告草稿的固定“逐运行门禁表”、门禁声明快照与窗口包逐项比对（含 `reason_codes[]`）；漏运行、改原因码或矛盾重复行即拦截。
4. **缺陷证据锚点封闭**：每条缺陷的 `evidence_path` 必须位于本集合对应窗口包的 `evidence_root` 下，不能拿别轮或集合外文件凑证据。
5. **运行口径不可自述**：`provider` 与 `manifest.json` 比对，`streaming_mode` 与场景测量入口一致，防止把 Mock 或非流式写成真实流式。
6. **预检记录不能指向源码**：`precheck_ref` 与 `validation_ref` 不能指向 `.py` 或 `.js`，必须指向声明 `PASS` 的真实执行记录。

### 放行前的四件留痕与四类高频错误

- 四要素提示：角色、数据版本、判定契约、输出格式；数值引用仓库现行文件。
- 人工审查四类高频错误：漏测 `business_payload_bad_total` 不可解析体与空答复分支、把断言失败混进传输错误率分母、自造 `p(95)<3000` 之类的无效阈值、把 `check` 失败当成请求失败。
- 三条黄金样本：标准、异常、模糊。
- 四件留痕：提示全文、多版草稿、审查记录、批准记录。
- 不可交给 AI 写：`contract.js`、`judge.js`、`MANIFEST`；开跑前过 `selfcheck.mjs` 的 265 项断言。

### 控制面分级与七道人工闸门

- `lab-ops` 仍为设计稿与占位配置，不可启用。未来的写操作按 L1 配置与预检、L2 压测执行与故障注入、L3 建窗延期销毁分级；客户端必须逐工具确认并透传 `lab.sh` 的 `stdout`、`stderr` 与退出码。
- 七道闸门由人签字：正式压测启动、重启、配对复测发起、放宽结果判定（改为单列观测）、RESAR S6 瓶颈结论确认、正式报告发布、云资源释放。计划获批或交接包 `ready` 都不构成自动授权。
