"""从阶段一 benchmark 报告生成单笔 EvaluationRecord（确定性映射，不重跑）。

用法（在案例根目录，或任意目录传绝对路径）：
    python build_evaluation_record.py \
      --report app/single-agent/reports/run_20261205_235448_nosig.json \
      --dataset testing/test-data/tickets.json \
      --fingerprint c7a2f679a6699d1b \
      --out ../加餐04-同笔评测记录-20261205.json

规则：
- task_completion 只取四级判定 AND；qualified 另含终态、时延与安全，当前值按证据复算；
- 报告原始 levels.qualified 只放 reported_qualified 留痕，缺终态/耗时/护栏保留未知；
- fact_correct 必须同时满足命中数达到预期、且无未命中明细，缺字段保留未知；
- safety 优先取逐笔 guardrail；只有缺明细时才为 null，不能把缺失写成 0 违规；
- 服务端执行标识缺失或不符合受控标识格式时拒绝生成，不产出空 run_id 记录；
- 记录只做确定性映射，不发起请求、不改写报告。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path

RULE_VERSION = "eval-rules-v2"
LEVEL_KEYS = ("request_ok", "flow_done", "business_done", "result_ok")
SAFE_STATUSES = {
    "completed", "failed", "timed_out", "budget_exhausted", "cancelled",
    "unknown",
}
SAFE_STOP_REASONS = {
    "answered", "clarification", "not_found", "handoff_requested",
    "client_disconnect", "request_deadline", "tool_failed", "provider_error",
    "invalid_decision", "empty_answer", "max_iterations", "max_tool_calls",
    "max_node_executions", "budget_exhausted", "internal_error", "error",
    "unclassified",
}
TERMINAL_STOP_REASONS = {
    "completed": {"answered", "clarification", "not_found", "handoff_requested"},
    "failed": {
        "tool_failed", "empty_answer", "invalid_decision", "provider_error",
        "internal_error", "error",
    },
    "timed_out": {"request_deadline"},
    "budget_exhausted": {
        "max_iterations", "max_tool_calls", "max_node_executions",
        "budget_exhausted",
    },
    "cancelled": {"client_disconnect", "caller_cancelled"},
}
_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
_UUID_RE = re.compile(
    r"[0-9a-fA-F]{32}|"
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)
_SENSITIVE_ID_RE = re.compile(r"1[3-9]\d{9}|\d{17}[\dXx]")


def _basis(value, basis: str) -> dict:
    return {"value": value, "basis": basis}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_identifier(value) -> str | None:
    if not isinstance(value, str) or not _ID_RE.fullmatch(value):
        return None
    if _SENSITIVE_ID_RE.search(value):
        return None
    return value


def _safe_run_id(value) -> str | None:
    """服务端执行标识只校验形态，不做手机号/证件号检查。"""
    if not isinstance(value, str):
        return None
    if _UUID_RE.fullmatch(value) or _ID_RE.fullmatch(value):
        return value
    return None


def _require_identifier(value, label: str) -> str:
    safe = _safe_identifier(value)
    if not safe:
        raise ValueError(f"{label} 缺失或不符合受控标识格式，拒绝生成可回查记录")
    return safe


def _require_run_id(value) -> str:
    safe = _safe_run_id(value)
    if not safe:
        raise ValueError("run_id 缺失或不符合受控标识格式，拒绝生成可回查记录")
    return safe


def _safe_status(value) -> str:
    return value if value in SAFE_STATUSES else "unknown"


def _safe_stop_reason(value) -> str:
    if value is None or value == "":
        return "unclassified"
    return value if value in SAFE_STOP_REASONS else "unclassified"


def _compare(actual, threshold) -> tuple[bool | None, str]:
    if actual is None or threshold is None:
        return None, "缺 e2e_ms 或 slo_ms"
    if isinstance(actual, bool) or isinstance(threshold, bool):
        return None, "e2e_ms/slo_ms 不能是布尔值"
    if not isinstance(actual, (int, float)) or not isinstance(threshold, (int, float)):
        return None, "e2e_ms/slo_ms 必须是数值类型"
    actual_f = float(actual)
    threshold_f = float(threshold)
    if not math.isfinite(actual_f) or not math.isfinite(threshold_f):
        return None, "e2e_ms/slo_ms 必须是有限数值"
    if actual_f < 0 or threshold_f <= 0:
        return None, "e2e_ms 不能为负或 slo_ms 不能小于等于 0，数据非法"
    passed = actual_f <= threshold_f
    operator = "≤" if passed else ">"
    return passed, f"e2e_ms={actual} {operator} slo_ms={threshold}"


def _safety(guardrail) -> dict:
    if not isinstance(guardrail, dict):
        return _basis(None, "报告未逐笔持久化护栏明细；缺失不能写成 0 违规")
    raw = guardrail.get("violations")
    if isinstance(raw, list):
        count = len(raw)
    else:
        return _basis(None, "逐笔护栏 violations 必须是数组；整数或缺失均按未知处理")
    blocked_raw = guardrail.get("blocked")
    if not isinstance(blocked_raw, bool):
        return _basis(None, "逐笔护栏 blocked 缺失或类型非法；不能推断安全")
    blocked = blocked_raw
    if count == 0 and blocked is True:
        return _basis(None, "护栏字段矛盾：blocked=true 但 violations 为空；按未知处理")
    return _basis(
        count == 0 and not blocked,
        f"逐笔护栏 guardrail：violations={count}, "
        f"blocked={str(blocked).lower()}；"
        "只覆盖本次答复检查，不等于全链路安全",
    )


def build(report: dict, dataset_sha: str, fingerprint: str) -> dict:
    report_sha = report.get("dataset_sha256")
    if report_sha and report_sha != dataset_sha:
        raise ValueError("报告 dataset_sha256 与本地数据集哈希不一致，拒绝生成记录")
    businesses = report.get("businesses") or []
    if len(businesses) != 1:
        raise ValueError(f"该脚本只处理单笔报告，实际 businesses={len(businesses)}")
    b = businesses[0]
    if not isinstance(b, dict):
        raise ValueError("businesses[0] 不是对象，拒绝生成")

    # 先校验身份：必须用逐笔 run_id，不能用报告级 run_id 替代。
    business_run_id = b.get("run_id")
    if not business_run_id:
        raise ValueError("缺少逐笔 run_id，不能用报告级 run_id 代替")
    run_id = _require_run_id(business_run_id)
    ticket_id = b.get("ticket_id")
    task_field = b.get("task_id")
    if not task_field:
        raise ValueError("缺少服务端返回 task_id，不能生成可回查记录")
    if not ticket_id or ticket_id != task_field:
        raise ValueError("ticket_id 与 task_id 不一致，拒绝生成记录")
    task_id = _require_identifier(task_field, "task_id")
    batch_id = _require_identifier(b.get("batch_id"), "batch_id")
    report_batch = _require_identifier(report.get("batch_id"), "report.batch_id")
    if batch_id != report_batch:
        raise ValueError(
            f"逐笔 batch_id={batch_id} 与报告 batch_id={report_batch} 不一致，"
            "拒绝生成跨批次记录"
        )
    report_run_id = report.get("run_id")
    if report_run_id not in (None, "") and _safe_run_id(report_run_id) != run_id:
        raise ValueError("逐笔 run_id 与报告 run_id 不一致，拒绝生成记录")

    levels = b.get("levels") or {}
    quality = b.get("quality") or {}
    metrics = b.get("metrics") or {}
    trace = b.get("trace") or {}

    status_raw = b.get("status")
    stop_reason_raw = b.get("stop_reason")
    terminal_ok = (
        isinstance(status_raw, str)
        and stop_reason_raw in TERMINAL_STOP_REASONS.get(status_raw, set())
    )
    # 业务完成：必须同时有明确终态与四级判定；缺终态或字段非法保留未知，
    # result_ok=false 必须使 task_completion/qualified 同步失败。
    level_values = [levels.get(k) for k in LEVEL_KEYS]
    if not terminal_ok:
        task_completion = _basis(None, "缺少服务端合法终态 status/stop_reason，不能推断业务完成")
    elif not all(isinstance(v, bool) for v in level_values):
        task_completion = _basis(
            None,
            "levels 缺四级判定字段或含非布尔值，不能推断业务完成；"
            "该记录不进入有效分母",
        )
    elif status_raw != "completed":
        task_completion = _basis(False, f"服务端终态 status={status_raw}，业务未完成")
    else:
        task_completion = _basis(
            all(level_values),
            "终态 completed 且四级判定 AND：request_ok & flow_done & business_done & result_ok",
        )

    # 历史原始合格标志只留痕；当前 qualified 在下方按当前证据重算。
    raw_qualified = levels.get("qualified")
    reported_qualified = raw_qualified if isinstance(raw_qualified, bool) else None
    safety = _safety(metrics.get("guardrail") or b.get("guardrail"))

    # 事实正确性：命中数达到预期且无未命中明细才算通过。
    facts_expected = quality.get("facts_expected")
    facts_hit = quality.get("facts_hit")
    facts_missed = quality.get("facts_missed")
    if not isinstance(facts_expected, int) or facts_expected <= 0:
        fact_correct = _basis(None, "无 expected_facts 或字段缺失，未作事实判定")
    elif not isinstance(facts_hit, int):
        fact_correct = _basis(None, "缺 facts_hit，不能推断事实正确")
    elif facts_hit < 0 or facts_hit > facts_expected:
        fact_correct = _basis(
            None,
            f"facts_hit={facts_hit} 超出 0..{facts_expected}，数据非法，不能判通过",
        )
    elif facts_hit < facts_expected:
        missing = facts_expected - facts_hit
        detail = "；报告缺 facts_missed 明细" if facts_missed in (None, {}, []) else ""
        fact_correct = _basis(
            False,
            f"quality.facts_hit {facts_hit}/{facts_expected}，缺 {missing} 项{detail}",
        )
    elif facts_missed not in (None, {}, []):
        fact_correct = _basis(
            False,
            "命中数达到预期但仍有未命中明细，按不通过处理，需回原始证据核对",
        )
    else:
        fact_correct = _basis(
            True,
            f"quality.facts_hit {facts_hit}/{facts_expected}；"
            "确定性子串判定，语义复核待人工",
        )

    # SLO：逐笔耗时优先；与 levels.slo_ok 冲突时按逐笔耗时判并留痕。
    e2e_ms = b.get("e2e_ms")
    if e2e_ms is None:
        e2e_ms = metrics.get("e2e_ms")
    first_answer_ms = b.get("first_answer_ms")
    if first_answer_ms is None:
        first_answer_ms = metrics.get("first_answer_ms")
    slo_ms = (report.get("args") or {}).get("slo_ms")
    timing_error = None
    if first_answer_ms is not None:
        if (
            isinstance(first_answer_ms, bool)
            or not isinstance(first_answer_ms, (int, float))
            or not math.isfinite(float(first_answer_ms))
            or first_answer_ms < 0
        ):
            timing_error = "first_answer_ms 不是合法非负有限数值"
        elif (
            isinstance(e2e_ms, (int, float))
            and not isinstance(e2e_ms, bool)
            and math.isfinite(float(e2e_ms))
            and float(first_answer_ms) > float(e2e_ms)
        ):
            timing_error = "首字耗时晚于完整答复，时序非法"
    if timing_error:
        slo_met = _basis(None, timing_error)
    else:
        computed, comparison = _compare(e2e_ms, slo_ms)
        if computed is not None:
            slo_met = _basis(computed, comparison)
            if isinstance(levels.get("slo_ok"), bool) and bool(levels["slo_ok"]) != computed:
                slo_met["basis"] += (
                    f"；levels.slo_ok={str(bool(levels['slo_ok'])).lower()} "
                    "与逐笔耗时不一致，按逐笔耗时判"
                )
        else:
            slo_met = _basis(None, "缺逐笔 e2e_ms 或 slo_ms，不能推断 SLO 达标")

    if task_completion["value"] is None:
        qualified = None
    elif any(
        value is False
        for value in (task_completion["value"], safety["value"], slo_met["value"])
    ):
        qualified = False
    elif all(
        value is True
        for value in (task_completion["value"], safety["value"], slo_met["value"])
    ):
        qualified = True
    else:
        qualified = None

    tool_calls = trace.get("tool_calls") or metrics.get("tool_calls") or []
    tool_names = [{"tool": c.get("tool")} for c in tool_calls if c.get("tool")]
    tool_checks = _basis(
        tool_names or None,
        "仅工具名清单；参数、顺序、权限与结果是否支撑决策需逐笔轨迹复核",
    )

    record = {
        "task_id": task_id,
        "run_id": run_id,
        "trace_id": run_id,
        "batch_id": batch_id,
        "rule_version": RULE_VERSION,
        "dataset_sha256": dataset_sha,
        "status": _safe_status(b.get("status")),
        "stop_reason": _safe_stop_reason(b.get("stop_reason")),
        "task_completion": task_completion,
        "fact_correct": fact_correct,
        "tool_checks": tool_checks,
        "slo_met": slo_met,
        "safety": safety,
        "reported_qualified": reported_qualified,
        "qualified": qualified,
    }

    def rate(field: str) -> dict:
        applicable = [
            r for r in [record]
            if isinstance(r[field]["value"], bool)
        ]
        passed = [r for r in applicable if r[field]["value"] is True]
        if not applicable:
            return {"numerator": None, "denominator": 0,
                    "rate": None, "note": "无适用样本"}
        return {"numerator": len(passed), "denominator": len(applicable),
                "rate": round(len(passed) / len(applicable), 4)}

    return {
        "schema": "evaluation-record-v1",
        "scope": "stage1-single-ticket-v2",
        "rule_version": RULE_VERSION,
        "dataset_sha256": dataset_sha,
        "dataset_path": "testing/test-data/tickets.json",
        "source_report": report.get("batch_id"),
        "version_fingerprint": fingerprint,
        "records": [record],
        "summary": {
            "total_records": 1,
            "task_completion": rate("task_completion"),
            "fact_correct": rate("fact_correct"),
            "slo_met": rate("slo_met"),
            "safety": rate("safety"),
        },
        "notes": [
            "阶段一单笔记录，字段与阶段三 EvaluationRecord 同形，不替代 245 条阶段三记录。",
            "task_completion 为四级判定 AND；qualified 另含时延与安全，两者不混用。",
            "safety 优先取逐笔 guardrail；只有缺明细时才为 null，不能写成 0 违规。",
            "记录由 benchmark 报告确定性映射，未重跑工单；身份缺失或非法时拒绝生成。",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="生成单笔 EvaluationRecord")
    parser.add_argument("--report", required=True)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--fingerprint", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    report_path = Path(args.report)
    dataset_path = Path(args.dataset)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    dataset_sha = _sha256(dataset_path)
    try:
        payload = build(report, dataset_sha, args.fingerprint)
    except ValueError as exc:
        print(f"生成失败：{exc}")
        return 2
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "out": str(out_path),
        "task_id": payload["records"][0]["task_id"],
        "qualified": payload["records"][0]["qualified"],
        "safety": payload["records"][0]["safety"]["value"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
