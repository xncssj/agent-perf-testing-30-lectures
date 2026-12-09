#!/usr/bin/env bash
# 加餐 02 非流式冒烟与 SSE 流式采集共用前置检查（Bash）
# 用法：在终端 B 先设置 CASE_ROOT 与 VENV_PY，再 source 本脚本并调用 preflight_local
preflight_local() {
  : "${CASE_ROOT:?请先设置 CASE_ROOT 为案例根目录 customer-service-ticket-system}"
  : "${VENV_PY:?请先设置 VENV_PY 为阶段一 .venv 的绝对解释器路径}"

  export BASE_URL="http://127.0.0.1:8000"
  export TICKETS="$CASE_ROOT/testing/test-data/tickets.json"
  export NO_PROXY="127.0.0.1,localhost"
  export no_proxy="127.0.0.1,localhost"
  unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
  unset GATEWAY_URL GATEWAY_ORIGIN GATEWAY_USERNAME GATEWAY_PASSWORD DATA_PROFILE_DIR K6_PROMETHEUS_RW_SERVER_URL

  curl -fsS --noproxy '*' "$BASE_URL/health" >/dev/null
  curl -fsS --noproxy '*' "$BASE_URL/version" > "$CASE_ROOT/app/single-agent/version.json"

  "$VENV_PY" -c '
import hashlib, json, os, pathlib, subprocess

case_root = pathlib.Path(os.environ["CASE_ROOT"])
tickets = pathlib.Path(os.environ["TICKETS"])
v = json.loads((case_root / "app/single-agent/version.json").read_text(encoding="utf-8"))
raw = tickets.read_bytes()
raw_sha = hashlib.sha256(raw).hexdigest()
norm_sha = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
blob_sha = hashlib.sha256(
    subprocess.check_output(["git", "cat-file", "blob", ":./testing/test-data/tickets.json"], cwd=str(case_root))
).hexdigest()

if v.get("provider") != "mock" or v.get("model") != "mock":
    raise SystemExit("非模拟模型身份，停跑：" + str(v.get("provider")) + "/" + str(v.get("model")))
if v.get("langfuse_enabled") is not False:
    raise SystemExit("Langfuse 导出未关闭，停跑：" + str(v.get("langfuse_enabled")))
if v.get("java_service_enabled") is not False:
    raise SystemExit("外部 Java 工具链未关闭，停跑：" + str(v.get("java_service_enabled")))
if v.get("stream_mode") != "real":
    raise SystemExit("非在线流式模式（stream_mode!=real），停跑：" + str(v.get("stream_mode")))
if v.get("file_hashes", {}).get("test-data/tickets.json") != raw_sha:
    raise SystemExit("服务端数据哈希与当前工作树不一致，停跑")
if norm_sha != blob_sha:
    raise SystemExit("工作树 LF 归一后与 Git 索引不一致，停跑")

print("preflight ok:", v.get("fingerprint"), "worktree:", raw_sha[:16], "index:", blob_sha[:16])
'
}
