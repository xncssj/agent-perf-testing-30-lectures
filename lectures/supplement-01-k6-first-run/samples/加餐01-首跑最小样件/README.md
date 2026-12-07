# 加餐 01 随课首跑最小样件（k6 v2.2.0）

本目录为《Agent 性能测试实战 30 讲》加餐 01 随课提供的零业务依赖首跑脚本与 2026-12-05 本机实跑对照样件，读者无需拉起完整客服工单后端即可独立复现最小门禁通过与失败对照。

## 文件清单

| 文件 | 字节数 | SHA-256（前 16 位） | 说明 |
|---|---:|---|---|
| `echo_server.py` | 6894 | `67c26665cfd4ef27` | 纯 Python 3 标准库本地回显服务（监听 `127.0.0.1:8899`） |
| `first.js` | 507 | `45987a5f9a141632` | 最小 k6 门禁脚本（1 VU、5 秒、两条阈值） |
| `summary-pass.json` | 3500 | `f7a224e19216cb59` | 正常路径 `/` 参考摘要原件（5/5 通过、P95 `11.84ms`、退出码 `0`） |
| `summary-fail.json` | 3204 | `6ffca8e5058b158a` | 错误路径 `/missing/` 参考摘要原件（0/5 通过、P95 `3.73ms`、退出码 `99`） |

## 快速复现步骤

前置条件：已安装 Python 3 与 [k6 v2.2.0](https://github.com/grafana/k6/releases/tag/v2.2.0)。**注意**：本轮新摘要一律输出到独立的 `out/` 子目录，避免覆盖随课参考原件；两轮均显式传入 `-e BASE_URL`，防止继承宿主机已有同名环境变量。

```bash
# 终端 A（在本目录执行）
python echo_server.py

# 终端 B（在本目录执行，Git Bash / macOS / Linux）
mkdir -p out
curl http://127.0.0.1:8899/
k6 run -e BASE_URL=http://127.0.0.1:8899 --summary-export=out/summary-pass.json first.js; echo "pass_exit=$?"
k6 run -e BASE_URL=http://127.0.0.1:8899/missing --summary-export=out/summary-fail.json first.js; echo "fail_exit=$?"
```

Windows PowerShell 在终端 B 改用 `$LASTEXITCODE` 查看退出码：

```powershell
New-Item -ItemType Directory -Force -Path out | Out-Null
curl.exe http://127.0.0.1:8899/
k6 run -e BASE_URL=http://127.0.0.1:8899 --summary-export=out/summary-pass.json first.js; Write-Output "pass_exit=$LASTEXITCODE"
k6 run -e BASE_URL=http://127.0.0.1:8899/missing --summary-export=out/summary-fail.json first.js; Write-Output "fail_exit=$LASTEXITCODE"
```
