#!/usr/bin/env python3
"""loki-readonly：Loki 日志只读查询 MCP 服务器（stdio 传输，仅标准库，零第三方依赖）。

定位：补齐 ops-mcp 工具层五域映射中日志域的 Agent 取数通道（见 ops/tools/ops-mcp/README.md）。

安全边界：
- 只实现 Loki HTTP 只读查询 API 的白名单子集（query/query_range/labels/label_values/series），
  全部 GET 请求，无任何写路径；路径与标签名做白名单校验，不透传任意 URL。
- 不持有凭据：Loki 3100 仅私网可达，本机经 tunnel.sh 隧道访问；连接目标经环境变量注入。

环境变量：
  LOKI_BASE_URL         Loki 根地址（云上形态 http://127.0.0.1:9310，本机形态 http://127.0.0.1:3100）
  LOKI_TIMEOUT_SECONDS  单次 HTTP 超时秒数（默认 30）

MCP stdio 传输：每行一个 JSON-RPC 2.0 消息；诊断日志只写 stderr，stdout 仅输出协议消息。

用法（客户端注册）：python3 <仓库>/ops/tools/ops-mcp/loki-readonly/server.py
"""

import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

# 兼容的 MCP 协议版本（新→旧）；initialize 时优先回显客户端请求的受支持版本
PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
SERVER_INFO = {"name": "loki-readonly", "version": "1.0.0"}

DEFAULT_LIMIT = 100
MAX_LIMIT = 5000
MAX_OUTPUT_CHARS = 400_000
LABEL_NAME_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")


class ToolError(Exception):
    """工具级错误：以 isError 结果返回给客户端，不中断 MCP 会话。"""


def log(message):
    sys.stderr.write("[loki-readonly] " + message + "\n")
    sys.stderr.flush()


def loki_base():
    return os.environ.get("LOKI_BASE_URL", "http://127.0.0.1:9310").rstrip("/")


def to_ns(value, field):
    """把时间参数转成 Unix 纳秒：支持 Unix 秒（10 位）、Unix 纳秒（19 位）与 RFC3339。"""
    text = str(value).strip()
    if re.fullmatch(r"\d{10}", text):
        return int(text) * 10**9
    if re.fullmatch(r"\d{19}", text):
        return int(text)
    iso = text
    if iso.endswith(("Z", "z")):
        iso = iso[:-1] + "+00:00"
    try:
        parsed = datetime.datetime.fromisoformat(iso)
    except ValueError:
        raise ToolError(field + " 时间格式无效：" + repr(value) + "（支持 RFC3339 或 Unix 秒）")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.timezone.utc)
    return int(parsed.timestamp() * 10**9)


def ns_to_rfc3339(ns):
    moment = datetime.datetime.fromtimestamp(int(ns) / 1e9, tz=datetime.timezone.utc)
    return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def loki_get(path, params):
    """只读 GET 白名单路径；错误以 ToolError 透传状态与响应片段，不吞不改。"""
    url = loki_base() + path + "?" + urllib.parse.urlencode(params)
    try:
        timeout = float(os.environ.get("LOKI_TIMEOUT_SECONDS", "30") or 30)
    except ValueError:
        timeout = 30.0
    request = urllib.request.Request(url, method="GET", headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:2000]
        raise ToolError("Loki 返回 HTTP " + str(exc.code) + "：" + detail)
    except urllib.error.URLError as exc:
        raise ToolError("Loki 不可达（" + loki_base() + "）：" + str(exc.reason) + "；云上形态请先建立云端 SSH 隧道")
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        raise ToolError("Loki 返回非 JSON 响应：" + body[:500])


def optional_range(args):
    """start/end 可选参数解析：未传则不限制窗口。"""
    params = {}
    if "start" in args and args["start"] not in (None, ""):
        params["start"] = to_ns(args["start"], "start")
    if "end" in args and args["end"] not in (None, ""):
        params["end"] = to_ns(args["end"], "end")
    if "start" in params and "end" in params and params["start"] > params["end"]:
        raise ToolError("start 不能晚于 end")
    return params


def clamp_limit(args):
    limit = args.get("limit", DEFAULT_LIMIT)
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ToolError("limit 必须是整数")
    return max(1, min(limit, MAX_LIMIT))


def summarize(data):
    """把 Loki 应答压成「标签 + RFC3339 时间戳 + 行」的紧凑结构，方便按 job/level 过滤阅读。"""
    if not isinstance(data, dict):
        return json.dumps(data, ensure_ascii=False)
    result = (data.get("data") or {}).get("result")
    if result is None:
        return json.dumps(data, ensure_ascii=False)
    streams = []
    for entry in result:
        streams.append({
            "labels": entry.get("stream", {}),
            "lines": [
                {"ts": ns_to_rfc3339(ns), "line": line}
                for ns, line in entry.get("values", [])
            ],
        })
    return json.dumps({"streams": streams}, ensure_ascii=False)


def require_query(args):
    query = args.get("query")
    if not isinstance(query, str) or not query.strip():
        raise ToolError('query 必填（LogQL，如 {job="agent"} |= ERROR）')
    return query


def tool_query_range(args):
    params = {"query": require_query(args)}
    params["start"] = to_ns(args["start"], "start")
    params["end"] = to_ns(args["end"], "end")
    if params["start"] > params["end"]:
        raise ToolError("start 不能晚于 end")
    direction = args.get("direction", "backward")
    if direction not in ("forward", "backward"):
        raise ToolError("direction 只能是 forward 或 backward")
    params["limit"] = clamp_limit(args)
    params["direction"] = direction
    return summarize(loki_get("/loki/api/v1/query_range", params))


def tool_query(args):
    params = {"query": require_query(args)}
    if "time" in args and args["time"] not in (None, ""):
        params["time"] = to_ns(args["time"], "time")
    params["limit"] = clamp_limit(args)
    return summarize(loki_get("/loki/api/v1/query", params))


def tool_labels(args):
    return json.dumps(loki_get("/loki/api/v1/labels", optional_range(args)), ensure_ascii=False)


def tool_label_values(args):
    label = args.get("label")
    if not isinstance(label, str) or not LABEL_NAME_RE.fullmatch(label):
        raise ToolError("label 必须是合法的 Loki 标签名（字母/下划线开头）")
    return json.dumps(loki_get("/loki/api/v1/label/" + label + "/values", optional_range(args)), ensure_ascii=False)


def tool_series(args):
    match = args.get("match")
    if not isinstance(match, str) or not match.strip():
        raise ToolError('match 必填（流选择器，如 {job="java-service"}）')
    params = {"match[]": match}
    params.update(optional_range(args))
    return json.dumps(loki_get("/loki/api/v1/series", params), ensure_ascii=False)


TIME_PROPS = {
    "start": {"type": "string", "description": "开始时间：RFC3339（如 2026-09-25T12:00:00Z）或 Unix 秒；不传则不限制"},
    "end": {"type": "string", "description": "结束时间：格式同 start"},
}
LIMIT_PROP = {"type": "integer", "description": "最多返回条数（默认 100，上限 5000）"}

TOOLS = [
    {
        "name": "query_range",
        "description": "按时间窗查询日志（LogQL）。云上序列的 job 标签为 compose 服务名，如 agent、java-service、mysql、gateway；k6 压测窗口内的错误聚类与异常栈用本工具取。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": 'LogQL 查询，如 {job="java-service"} |= ERROR'},
                "start": TIME_PROPS["start"],
                "end": TIME_PROPS["end"],
                "limit": LIMIT_PROP,
                "direction": {"type": "string", "enum": ["forward", "backward"], "description": "forward=从 start 起取，backward=从 end 往回取（默认）"},
            },
            "required": ["query", "start", "end"],
        },
    },
    {
        "name": "query",
        "description": "在单个时间点（默认当前）查询日志，适合核对最新日志是否在增长。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "LogQL 查询"},
                "time": {"type": "string", "description": "求值时间点：RFC3339 或 Unix 秒；不传为当前"},
                "limit": LIMIT_PROP,
            },
            "required": ["query"],
        },
    },
    {
        "name": "labels",
        "description": "列出可用日志标签名（如 job、container、level、status、compose_project、stream）。",
        "inputSchema": {"type": "object", "properties": {"start": TIME_PROPS["start"], "end": TIME_PROPS["end"]}},
    },
    {
        "name": "label_values",
        "description": "列出某个标签的全部取值（如 job 的全部容器服务名），用于先探明有哪些日志流再下查询。",
        "inputSchema": {
            "type": "object",
            "properties": {"label": {"type": "string", "description": "标签名"}, "start": TIME_PROPS["start"], "end": TIME_PROPS["end"]},
            "required": ["label"],
        },
    },
    {
        "name": "series",
        "description": "按流选择器列出命中的日志序列及其标签集。",
        "inputSchema": {
            "type": "object",
            "properties": {"match": {"type": "string", "description": '流选择器，如 {job="java-service"} 或 {job=~"agent.*"}'}, "start": TIME_PROPS["start"], "end": TIME_PROPS["end"]},
            "required": ["match"],
        },
    },
]

HANDLERS = {
    "query_range": tool_query_range,
    "query": tool_query,
    "labels": tool_labels,
    "label_values": tool_label_values,
    "series": tool_series,
}


def handle_tools_call(msg_id, params):
    name = params.get("name")
    arguments = params.get("arguments") or {}
    try:
        handler = HANDLERS.get(name)
        if handler is None:
            raise ToolError("未知工具：" + str(name))
        text = handler(arguments)
        if len(text) > MAX_OUTPUT_CHARS:
            text = text[:MAX_OUTPUT_CHARS] + "\n…[截断：输出超过 " + str(MAX_OUTPUT_CHARS) + " 字符，请缩小时间窗或 limit]"
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"content": [{"type": "text", "text": text}], "isError": False}}
    except ToolError as exc:
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"content": [{"type": "text", "text": str(exc)}], "isError": True}}
    except Exception as exc:  # 兜底：任何异常都以工具错误返回，保持会话存活
        log("未预期异常：" + repr(exc))
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"content": [{"type": "text", "text": "内部错误：" + str(exc)}], "isError": True}}


def handle_message(message):
    method = message.get("method")
    msg_id = message.get("id")
    if method == "initialize":
        requested = (message.get("params") or {}).get("protocolVersion")
        version = requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[-1]
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"protocolVersion": version, "capabilities": {"tools": {}}, "serverInfo": SERVER_INFO}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        return handle_tools_call(msg_id, message.get("params") or {})
    if msg_id is None:
        return None  # 通知（initialized/cancelled 等）：无需响应
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": "方法不存在：" + str(method)}}


def main():
    log("启动，目标 " + loki_base())
    for raw in sys.stdin.buffer:
        raw = raw.strip()
        if not raw:
            continue
        try:
            message = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            log("忽略无法解析的消息：" + raw[:200].decode("utf-8", "replace"))
            continue
        response = handle_message(message)
        if response is None:
            continue
        sys.stdout.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
        sys.stdout.flush()
    log("stdin 关闭，退出")


if __name__ == "__main__":
    main()
