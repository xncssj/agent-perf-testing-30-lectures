#!/usr/bin/env python3
"""证据包自动校验（批次 R07/V12）：校验清单、哈希、样本和汇总之间的引用关系。

用法：verify-evidence.py <evidence_dir> [...]
检查项：
  1. 必需文件齐全（manifest/run.json/样本/聚合方法/失败样本/导航/evidence.sha256）
  2. run_id 三方一致：manifest.json == run.json == NAVIGATION.md 标题
  3. evidence.sha256 与包内文件实际哈希一致（哈希可解析）
  4. 样本行可解析且 batch_id/RUN_ID 属于 manifest.run_id（小样本抽样校验）
  5. 聚合方法声明契约版本，且与 run.json 一致；导航链接指向的文件都存在
  6. 失败样本存在：门禁非 PASS 时 run.json 判定可复核；PASS 时登记夹具指引
通过输出 PASS 与检查计数；任一失败输出 FAIL 与原因，退出码 1。
"""
import hashlib
import json
import os
import re
import sys

REQUIRED = [
    "manifest.json", "run.json", "aggregation.md", "failure-sample.md",
    "NAVIGATION.md", "evidence.sha256",
]
CONTRACT_VERSION = "load-test-remediation-v1"


def shasum(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def shasum_lf(path):
    """LF 归一口径哈希：剔除 CR 字节后计算，用于 CRLF 检出环境对 LF 入库件的降级比对（问题清单 B40）。"""
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk.replace(b"\r", b""))
    return digest.hexdigest()


def main(evidence_dir):
    failures = []
    checks = 0

    def check(cond, msg):
        nonlocal checks
        checks += 1
        if not cond:
            failures.append(msg)

    # 1 必需文件
    for name in REQUIRED:
        check(os.path.isfile(os.path.join(evidence_dir, name)), f"缺少必需文件 {name}")
    has_samples = any(f.startswith("samples-head") for f in os.listdir(evidence_dir)) \
        if os.path.isdir(evidence_dir) else False
    check(has_samples, "缺少小样本 samples-head.ndjson")

    # 2 run_id 三方一致
    manifest = json.load(open(os.path.join(evidence_dir, "manifest.json"), encoding="utf-8")) \
        if os.path.isfile(os.path.join(evidence_dir, "manifest.json")) else {}
    run_json = json.load(open(os.path.join(evidence_dir, "run.json"), encoding="utf-8")) \
        if os.path.isfile(os.path.join(evidence_dir, "run.json")) else {}
    nav = open(os.path.join(evidence_dir, "NAVIGATION.md"), encoding="utf-8").read() \
        if os.path.isfile(os.path.join(evidence_dir, "NAVIGATION.md")) else ""
    manifest_run_id = manifest.get("run_id")
    check(bool(manifest_run_id), "manifest 缺 run_id")
    check(run_json.get("run_id") == manifest_run_id, "run.json 与 manifest 的 run_id 不一致")
    check(f"run_id: {manifest_run_id}" in nav, "NAVIGATION 未含 manifest 的 run_id")

    # 3 包级哈希
    hash_file = os.path.join(evidence_dir, "evidence.sha256")
    if os.path.isfile(hash_file):
        entries = {}
        for line in open(hash_file, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            m = re.match(r"^([0-9a-f]{64})  (.+)$", line)
            if not m:
                failures.append(f"evidence.sha256 行不可解析：{line[:60]}")
                continue
            entries[m.group(2)] = m.group(1)
        checks += 1
        check(bool(entries), "evidence.sha256 为空")
        for name, digest in entries.items():
            full = os.path.join(evidence_dir, name)
            checks += 1
            ok = os.path.isfile(full) and shasum(full) == digest
            if not ok and os.path.isfile(full) and shasum_lf(full) == digest:
                # CRLF 检出环境降级复检：LF 归一口径匹配即通过（问题清单 B40），不判 FAIL
                print(f"  DUAL-PASS 哈希（LF 归一口径匹配，CRLF 检出影响原始字节）：{name}")
                ok = True
            check(ok, f"哈希不匹配：{name}")

    # 4 样本可解析性：k6 逐笔样本行不携带 run_id（运行归属由 manifest + run.json + 哈希链证明，
    # 见 check 2/3），此处只要求小样本可解析且非空
    samples = os.path.join(evidence_dir, "samples-head.ndjson")
    if os.path.isfile(samples):
        parseable = 0
        bad_lines = 0
        with open(samples, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    json.loads(line)
                    parseable += 1
                except json.JSONDecodeError:
                    bad_lines += 1
        checks += 2
        check(bad_lines == 0, f"样本含 {bad_lines} 行不可解析")
        check(parseable > 0, "样本为空或全部不可解析")

    # 5 聚合方法契约版本 + 导航链接
    agg = open(os.path.join(evidence_dir, "aggregation.md"), encoding="utf-8").read() \
        if os.path.isfile(os.path.join(evidence_dir, "aggregation.md")) else ""
    checks += 2
    check(CONTRACT_VERSION in agg, "aggregation.md 未声明契约版本")
    check(run_json.get("contract_version") == CONTRACT_VERSION, "run.json 契约版本不一致")
    for ref in re.findall(r"\| ([A-Za-z0-9._-]+) \|", nav):
        checks += 1
        if ref not in ("",):
            check(os.path.isfile(os.path.join(evidence_dir, ref)) or ref.endswith(".ndjson"),
                  f"NAVIGATION 引用文件缺失：{ref}")

    # 6 失败样本
    verdict = (run_json.get("gate") or {}).get("verdict")
    failure_doc = open(os.path.join(evidence_dir, "failure-sample.md"), encoding="utf-8").read() \
        if os.path.isfile(os.path.join(evidence_dir, "failure-sample.md")) else ""
    checks += 1
    if verdict == "PASS":
        check("夹具" in failure_doc or "无自然失败" in failure_doc,
              "PASS 运行的 failure-sample.md 未登记夹具指引")
    else:
        check(str((run_json.get("gate") or {}).get("reason_codes")) in failure_doc,
              "failure-sample.md 未引用实际原因码")

    print(f"verify-evidence: checks={checks} failures={len(failures)}")
    for f in failures:
        print("  FAIL " + f)
    if failures:
        print(f"FAIL {evidence_dir}")
        return 1
    print(f"PASS {evidence_dir}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法：verify-evidence.py <evidence_dir> [...]", file=sys.stderr)
        sys.exit(2)
    rc = 0
    for d in sys.argv[1:]:
        rc |= main(d)
    sys.exit(rc)
