"""加餐 03 / 05 共用脱敏教学包离线复跑与三判例校验脚本。

用法：
  python verify_teaching_pack.py                  # 判例 1：证据齐备（PASS）
  python verify_teaching_pack.py --case mixed-run # 判例 2：混入其他轮次（FAIL）
  python verify_teaching_pack.py --case missing-evidence # 判例 3：缺少原始证据（NOT_VERIFIED）
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys


def sha256_lf(path: Path) -> str:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def verify_hashes(pack_dir: Path) -> list[str]:
    errors: list[str] = []
    sha_file = pack_dir / "teaching-pack.sha256"
    if not sha_file.is_file():
        return ["缺少哈希清单文件：teaching-pack.sha256"]
    for line in sha_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        expected, rel = line.split(None, 1)
        target = pack_dir / rel.strip()
        if not target.is_file():
            errors.append(f"缺少文件：{rel}")
            continue
        actual = sha256_lf(target)
        if actual != expected:
            errors.append(f"哈希不一致：{rel} (expected={expected[:16]}, actual={actual[:16]})")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="离线复核加餐 03/05 共用脱敏教学包")
    parser.add_argument(
        "--case",
        choices=["ok", "mixed-run", "missing-evidence"],
        default="ok",
        help="选择复核判例：ok（证据齐备）、mixed-run（混入其他轮次）、missing-evidence（缺少原始证据）",
    )
    args = parser.parse_args()

    pack_dir = Path(__file__).resolve().parent
    hash_errors = verify_hashes(pack_dir)
    if hash_errors:
        print("[FAIL] 教学包哈希校验未通过：")
        for err in hash_errors:
            print("  -", err)
        return 1

    win = json.loads((pack_dir / "window-summary.json").read_text(encoding="utf-8"))
    run = json.loads((pack_dir / "run-sanitized.json").read_text(encoding="utf-8"))
    man = json.loads((pack_dir / "manifest-sanitized.json").read_text(encoding="utf-8"))
    qcond = json.loads((pack_dir / "query-conditions.json").read_text(encoding="utf-8"))

    # 判例模拟（仅在内存中构造，不改动磁盘文件）
    if args.case == "mixed-run":
        run["run_id"] = "20261014-v12-real1-c1"
    elif args.case == "missing-evidence":
        run["evidence"]["events/environment.ndjson"]["present"] = False

    expected_run_id = win["run_id"]
    print(f"=== 离线复核判例：{args.case} ===")
    print(f"目标轮次：{expected_run_id} | 计量窗：{win['measured_window']['start']} ~ {win['measured_window']['end']}")
    print("哈希核对：5/5 文件通过（LF 归一口径）")

    # 1. 跨文件 run_id 一致性
    ids = {
        "window-summary": win.get("run_id"),
        "run-sanitized": run.get("run_id"),
        "manifest-sanitized": man.get("run_id"),
        "query-conditions": qcond.get("run_id"),
    }
    mismatched = {k: v for k, v in ids.items() if v != expected_run_id}
    if mismatched:
        print(f"判定结果：FAIL（阻断——混入其他轮次：{mismatched}）")
        print("补证动作：按 expected_run_id 重新拉取同轮 run.json 与 manifest.json，作废跨轮混拼结论，严禁带错轮次进入报告。")
        return 2

    # 2. 必需安全证据完整性
    missing = [
        ev
        for ev in run.get("required_safety_evidence", [])
        if not run.get("evidence", {}).get(ev, {}).get("present", False)
    ]
    if missing:
        print(f"判定结果：NOT_VERIFIED（未验证——缺少必需原始证据：{missing}）")
        print("补证动作：回对象存储或控制机运行目录补收缺失的监控事件文件并重跑 verify-run.py；无法补齐时保持 NOT_VERIFIED，不手工伪造事件文件。")
        return 3

    # 3. 证据覆盖边界提示（covers_measured 只代表有交集）
    ev_env = run["evidence"]["events/environment.ndjson"]
    ev_biz = run["evidence"]["events/business.ndjson"]
    print(
        f"门禁读数：verdict={run['gate']['verdict']} | "
        f"qualified_rate={run['gate']['evaluated_from']['qualified_rate']:.4f} | "
        f"error_rate={run['gate']['evaluated_from']['error_rate']} | "
        f"e2e_p90={run['gate']['evaluated_from']['e2e_client_wall_p90_ms']}ms / SLO={run['gate']['evaluated_from']['e2e_slo_ms']}ms"
    )
    print(
        f"覆盖边界提醒：environment last_ts={ev_env['last_ts']}、business last_ts={ev_biz['last_ts']}，"
        f"均早于 measured.end={run['windows_actual']['measured']['end']}（covers_measured=true 仅代表时间范围有交集）。"
    )
    print(
        f"跨源日志边界：{qcond['loki_query_template']['historical_archive_status']}（历史轮无同窗 Loki 原始返回，跨源日志结论须登记为 NOT_VERIFIED）。"
    )
    print("判定结果：PASS（门禁与包内哈希可复核；结论范围限阶段一 b0 基准 33 笔真实模型样本，不推论容量上限）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
