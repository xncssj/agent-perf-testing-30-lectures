#!/usr/bin/env python3
"""证据包封装：把一次运行的可引用证据入库为最小可复核集合。

用法：package-evidence.py <run_dir> <evidence_dir> [--note 说明]
入库内容：
  1. samples-head.ndjson —— 脱敏小样本（k6 逐笔采样的前 N 行，默认 200）
  2. manifest.json       —— 运行清单副本
  3. hashes.sha256       —— 运行目录产物哈希清单副本
  4. run.json            —— 聚合器判定（含三态门禁与排除说明）
  5. levels.json         —— C1 逐档容量摘要（如存在；k6 侧预判定件，`gate` 字段为占位值）
  5b. levels-authoritative.json —— C1 **权威逐档判定**（如存在；聚合器 verify-run.py 写入的
                             `summary/levels.json`）。两者同名不同层，引用判定必须用这一份
  6. aggregation.md      —— 聚合方法与版本说明（工具版本、入口、门禁规则、聚合口径）
  7. failure-sample.md   —— 失败/未验证样本：优先取运行内失败请求样本；无自然失败时登记
                            熔断事件或 NOT_VERIFIED 夹具，不伪造实测失败
  8. NAVIGATION.md       —— 导航链接：每个文件证明什么、如何相互解析

原始产物保留在运行目录（可不入库）；本脚本只复制不移动，不修改任何原始文件。
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

SAMPLE_HEAD_LINES = 200


def shasum(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def k6_version():
    try:
        return subprocess.run(["k6", "version"], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return "unknown"


def head_samples(src, dst, limit=SAMPLE_HEAD_LINES):
    """脱敏小样本：逐笔采样的前 N 行（本数据集为公开基准数据，无个人敏感信息；
    命令与工单文本均为合成数据集内容，保留原文以可复核判定）。"""
    count = 0
    with open(src, encoding="utf-8") as src_fh, open(dst, "w", encoding="utf-8") as dst_fh:
        for line in src_fh:
            if count >= limit:
                break
            dst_fh.write(line)
            count += 1
    return count


def main(run_dir, evidence_dir, note="", extras=None):
    run_json_path = os.path.join(run_dir, "summary", "run.json")
    if not os.path.isfile(run_json_path):
        print("错误：运行目录缺少 summary/run.json（先执行 verify-run.py）", file=sys.stderr)
        return 2
    run_json = json.load(open(run_json_path, encoding="utf-8"))
    run_id = run_json.get("run_id") or os.path.basename(run_dir.rstrip("/"))

    os.makedirs(evidence_dir, exist_ok=True)
    copied = []

    def copy(src, name):
        if os.path.isfile(src):
            shutil.copyfile(src, os.path.join(evidence_dir, name))
            copied.append(name)

    # 1—4 必需项
    samples_src = os.path.join(run_dir, "raw", "k6-samples.ndjson")
    if os.path.isfile(samples_src):
        n = head_samples(samples_src, os.path.join(evidence_dir, "samples-head.ndjson"))
        copied.append(f"samples-head.ndjson（前 {n} 行）")
    copy(os.path.join(run_dir, "manifest.json"), "manifest.json")
    copy(os.path.join(run_dir, "hashes.sha256"), "hashes.sha256")
    copy(run_json_path, "run.json")
    # 5 C1 逐档：两份都进包，分名落位（2026-10-17 修复 B20）
    #   raw/k6-levels.json      —— k6 侧逐档容量摘要（预判定件，gate 字段按缺清单预置占位）
    #   summary/levels.json     —— 聚合器逐档复核后的权威判定（verify-run.py 产出）
    # 旧版只镜像前者且命名为 levels.json，导致入库包一律显示 NOT_VERIFIED 被误读为判定不合格；
    # 保留 levels.json 名称维持既有包引用兼容，权威件另起明确名字。
    copy(os.path.join(run_dir, "raw", "k6-levels.json"), "levels.json")
    copy(os.path.join(run_dir, "summary", "levels.json"), "levels-authoritative.json")
    if not os.path.isfile(os.path.join(run_dir, "summary", "levels.json")) \
            and os.path.isfile(os.path.join(run_dir, "raw", "k6-levels.json")):
        print("提示：本运行缺 summary/levels.json（先跑 verify-run.py 才有权威逐档判定）；"
              "本包只含摘要件 levels.json", file=sys.stderr)

    # 6 聚合方法
    manifest = json.load(open(os.path.join(evidence_dir, "manifest.json"), encoding="utf-8")) \
        if os.path.isfile(os.path.join(evidence_dir, "manifest.json")) else {}
    aggregation = f"""# 聚合方法与版本（run_id: {run_id}）

- 契约版本：`{run_json.get("contract_version")}`
- 发压工具：{k6_version() or "未知"}；入口：`k6-suite/scenarios/`（工厂）+ 各阶段 `tests/performance/k6/`（薄入口）
- 启动与编排：`k6-suite/orchestrator/run-isolated.sh`（manifest/真实 PID/角色事件/熔断事件）
- 聚合器：`k6-suite/orchestrator/verify-run.py`（三态门禁：证据校验 → 阈值等值判定 → PASS/FAIL/NOT_VERIFIED）
- 逐档摘要：`k6-suite/lib/board.js computeLevelSummaries`（仅 C1；每档稳定期不入分母）→ 落 `raw/k6-levels.json`，入库为 `levels.json`（**预判定件，`gate` 为占位值**）
- 逐档判定：`k6-suite/orchestrator/verify-run.py` 逐档复核 qr／err／P90 后写 `summary/levels.json`，入库为 `levels-authoritative.json`（**档级判定以此件为准**）
- 门禁阈值：qualified_rate >= 0.90、error_rate <= 0.005、e2e_p90_ms <= {manifest.get("thresholds", {}).get("e2e_slo_ms", "N/A")}（等于边界即达标）
- Goodput：合格业务数 ÷ manifest measured 窗口实际秒数；Token/成本同窗口
- 基线提交：`{manifest.get("baseline_commit", "unknown")}`
- 运行参数：`{json.dumps(manifest.get("parameters", {}), ensure_ascii=False)}`
{("- 备注：" + note) if note else ""}
"""
    with open(os.path.join(evidence_dir, "aggregation.md"), "w", encoding="utf-8") as fh:
        fh.write(aggregation)
    copied.append("aggregation.md")

    # 7 失败/未验证样本
    verdict = run_json.get("gate", {}).get("verdict")
    failure = f"""# 失败/未验证样本（run_id: {run_id}）

- 门禁判定：`{verdict}`（原因码：`{run_json.get("gate", {}).get("reason_codes")}`）
"""
    if verdict != "PASS":
        failure += f"""- 本次运行即为未验证样本：排除说明见 run.json `goodput_exclusion`
- 熔断事件：`{len(open(os.path.join(run_dir, 'fuse', 'events.ndjson')).readlines()) if os.path.isfile(os.path.join(run_dir, 'fuse', 'events.ndjson')) else 0}` 条（原文见运行目录 fuse/events.ndjson，本包登记其存在与哈希）
"""
    else:
        failure += """- 本次运行无自然失败（PASS）。不伪造失败样本：以可重复的验收夹具为替代证据——
  参见 `k6-suite/selfcheck.mjs` H 区（三态门禁夹具：H3/H4）与熔断注入运行记录，
  夹具可重复执行验证失败路径。
"""
    with open(os.path.join(evidence_dir, "failure-sample.md"), "w", encoding="utf-8") as fh:
        fh.write(failure)
    copied.append("failure-sample.md")

    # 专项证据（B6）：按 --extra 平铺复制到包根，命名 specialty-<type>-<run_id>.*；
    # 包级 evidence.sha256 在末尾统一实算，专项件与业务件同一校验口径。
    extra_names = []
    for src in (extras or []):
        if os.path.isdir(src):
            for name in sorted(os.listdir(src)):
                full = os.path.join(src, name)
                if os.path.isfile(full):
                    extra_names.append((full, name))
        elif os.path.isfile(src):
            extra_names.append((src, os.path.basename(src)))
        else:
            print(f"错误：--extra 路径不存在：{src}", file=sys.stderr)
            return 2
    seen_extra = set()
    for src, name in extra_names:
        if os.sep in name or (os.altsep and os.altsep in name) or name in ("", ".", ".."):
            print(f"错误：专项证据文件名非法（不得含路径分隔符）：{name}", file=sys.stderr)
            return 2
        dest = os.path.join(evidence_dir, name)
        if os.path.exists(dest) or name in seen_extra:
            print(f"错误：专项证据与包内文件重名：{name}", file=sys.stderr)
            return 2
        shutil.copyfile(src, dest)
        seen_extra.add(name)
        copied.append(name)

    # 8 导航（两份档级文件分列并写明层级；仅在包内实际存在时列出）
    has_levels = os.path.isfile(os.path.join(evidence_dir, "levels.json"))
    has_auth = os.path.isfile(os.path.join(evidence_dir, "levels-authoritative.json"))
    levels_row = ("| levels.json | C1 逐档**容量摘要（预判定件）**：k6 侧 `raw/k6-levels.json` 的副本，`gate` 字段按缺清单预置占位，**不是判定结论** | 每档 run_id 与 manifest 一致；档级**判定**见 levels-authoritative.json |\n"
                  if has_levels else "")
    auth_row = ("| levels-authoritative.json | C1 **权威逐档判定**：聚合器 `verify-run.py` 在运行级证据链下逐档复核 qr／err／P90 后写入的 `summary/levels.json` | 判定以本件为准；与本包 levels.json（摘要件）分属两个层级，两者不一致时不得用摘要件覆盖判定 |\n"
                if has_auth else "")
    extra_rows = "".join(
        f"| {name} | 专项证据（--extra 平铺入包） | 哈希由 evidence.sha256 实算校验 |\n"
        for name in seen_extra
    )
    nav = f"""# 证据导航（run_id: {run_id}）

| 文件 | 证明什么 | 与其他文件的解析关系 |
|---|---|---|
| manifest.json | 运行身份、参数、阈值、必需证据清单 | run_id 与 run.json/样本一致；thresholds 与 aggregation.md 一致 |
| samples-head.ndjson | 逐笔原始样本（前 {SAMPLE_HEAD_LINES} 行） | 运行归属经 manifest + run.json + hashes.sha256 链证明 |
| run.json | 三态门禁判定、实际窗口、证据报告 | 依据 manifest + 事件证据计算；verdict 与 failure-sample.md 一致 |
| hashes.sha256 | 运行目录全部产物哈希 | 原始产物以哈希唯一定位；本包文件不在其列（包级校验见 verify-evidence.py） |
{levels_row}{auth_row}| aggregation.md | 工具版本、入口、聚合口径 | 复现步骤；契约版本与 run.json 一致 |
| failure-sample.md | 失败/未验证证据或夹具指引 | 引用 run.json 判定与 selfcheck 夹具 |
{extra_rows}
"""
    with open(os.path.join(evidence_dir, "NAVIGATION.md"), "w", encoding="utf-8") as fh:
        fh.write(nav)
    copied.append("NAVIGATION.md")

    # 包级哈希
    with open(os.path.join(evidence_dir, "evidence.sha256"), "w", encoding="utf-8") as fh:
        for name in sorted(os.listdir(evidence_dir)):
            full = os.path.join(evidence_dir, name)
            if name == "evidence.sha256" or not os.path.isfile(full):
                continue
            fh.write(f"{shasum(full)}  {name}\n")

    print(f"证据包已封装：{evidence_dir}")
    print("内容：" + "、".join(copied))
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if len(argv) < 2:
        print("用法：package-evidence.py <run_dir> <evidence_dir> [--note 说明] [--extra <文件或目录>]...",
              file=sys.stderr)
        sys.exit(2)
    run_dir, evidence_dir = argv[0], argv[1]
    note = ""
    extras = []
    index = 2
    while index < len(argv):
        if argv[index] == "--note" and index + 1 < len(argv):
            note = argv[index + 1]
            index += 2
        elif argv[index] == "--extra" and index + 1 < len(argv):
            extras.append(argv[index + 1])
            index += 2
        else:
            print(f"错误：无法解析参数 {argv[index]}", file=sys.stderr)
            sys.exit(2)
    sys.exit(main(run_dir, evidence_dir, note, extras))
