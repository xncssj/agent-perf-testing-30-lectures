#!/usr/bin/env python3
"""pt-handoff 交接包静态校验器（协作体系契约 v2）。

用法（在案例根 case/customer-service-ticket-system/ 下执行）：

    python testing/performance-test/tools/pt_handoff_check.py <交接包.json> [更多.json ...]
        [--root <案例根>] [--no-ref-check] [--test-mode]

v2 行为要点：

- `pt-agent-handoff-v1` 包按跨版本规则直接拒绝（旧版夹具即拒绝测试）。
- 正常模式对窗口包执行 §1.4 真实产物只读比对：`run_id` 三方一致、
  `measured_window` 与 `summary/run.json` 的 `windows_actual.measured` 逐项相等、
  `gate.verdict`/`gate.reason_codes[]` 原样相等、`required_safety_evidence`
  均已在哈希清单登记、`evidence_root` 证据包内本地文件哈希按原始字节或
  CRLF 归一后双口径实算一致（入库产物为 LF，Windows 检出有字节差异）。
  核心件不可本地读取（仅归档标识）、测量窗不符或安全证据缺失时不得 `ready`。
- `--test-mode` 仅供夹具：允许虚拟归档标识（`scheme://`）与快照侧车代替
  真实运行产物完成结构回归；真实包验证不得使用。
- 收尾包对报告草稿「逐运行门禁表」、`gate_claims_ref` 快照与窗口包做三方核对；
- 字段类型错误返回带字段定位的结构化发现，不抛未处理异常。

退出码：0 = 全部通过；1 = 存在校验发现；2 = 用法错误。
本校验器只做静态与结构判定：证明交接包与所引产物自洽，不证明业务、
模型质量或性能结果，也不会因交接包 ready 覆盖 002 运行门禁；
报告草稿自由文本的结论语义仍由人工审定。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SCHEMA_VERSION = "pt-agent-handoff-v2"
LEGACY_SCHEMA = "pt-agent-handoff-v1"
STAGES = ("preparation", "window", "closeout")
HANDOFF_STATUSES = ("ready", "blocked", "needs_review")
GATE_VERDICTS = ("PASS", "FAIL", "NOT_VERIFIED")
DEFECT_CATEGORIES = ("A", "B", "C", "D")
ANALYSIS_STEP_STATUSES = ("done", "not_applicable", "candidate", "pending")
WINDOW_REQUIRED_ARTIFACTS = (
    "samples",
    "environment_events",
    "business_events",
    "summary_run",
    "hashes",
)
# ready 之外的状态允许证据仍在补齐；ready 时核心件必须本地可读
WINDOW_CORE_ARTIFACTS = ("summary_run", "hashes")
CALIBER_FIELDS = (
    "data_version",
    "environment",
    "provider",
    "streaming",
    "measurement_caliber",
)

REGISTERED_ROLES = frozenset(
    {
        "main-agent",
        "k6-window-director",
        "pt-requirement-analyst",
        "pt-scenario-designer",
        "pt-data-preparer",
        "pt-script-designer",
        "pt-load-runner",
        "pt-env-monitor",
        "pt-business-monitor",
        "pt-window-analyst",
        "pt-defect-recorder",
        "pt-report-drafter",
        "resar-s1-pressure-data",
        "resar-s2-architecture",
        "resar-s3-time-split",
        "resar-s4-global-observability",
        "resar-s5-trace-eval",
        "resar-s6-bottleneck-judge",
        "resar-s7-optimize-regress",
    }
)

ENVELOPE_REQUIRED_STRINGS = (
    "schema_version",
    "packet_id",
    "campaign_id",
    "stage",
    "producer_role",
    "consumer_role",
    "created_at",
    "handoff_status",
)
ENVELOPE_REQUIRED_LISTS = (
    "input_refs",
    "output_refs",
    "evidence_refs",
    "unknowns",
    "limitations",
    "status_reasons",
)


PROGRAM_EXTENSIONS = frozenset({".py", ".js", ".mjs", ".ts", ".sh", ".go"})


def is_hex_digest(value) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


def normalize_digest(value) -> str | None:
    """哈希双记法归一：`sha256:<hex>` 与裸 `<hex>` 统一为裸十六进制。"""

    if not isinstance(value, str):
        return None
    if value.startswith("sha256:"):
        value = value[len("sha256:"):]
    return value if is_hex_digest(value) else None


def file_sha_variants(path: Path) -> set[str]:
    """原始字节与 CRLF 归一后双口径哈希（兼容 LF 入库产物在 Windows 的检出）。"""

    raw = path.read_bytes()
    return {
        hashlib.sha256(raw).hexdigest(),
        hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest(),
    }


def parse_sha256_list(text: str) -> dict[str, str]:
    """解析 sha256sum 格式清单：`<hex>␣␣<path>` 每行一项；坏行返回 None 表示不可解析。"""

    listed: dict[str, str] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) == 2 and is_hex_digest(parts[0]):
            listed[parts[1]] = parts[0]
        else:
            return None  # 严格模式：出现任何不可解析行即整份清单无效
    return listed


def parse_gate_table(markdown: str) -> list[list[str]]:
    """解析报告草稿中固定的「逐运行门禁表」：标题下到下一标题前的表格行。"""

    rows: list[list[str]] = []
    in_section = False
    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            if in_section:
                break
            if "逐运行门禁表" in stripped:
                in_section = True
            continue
        if in_section and stripped.startswith("|"):
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if len(cells) < 2:
                continue
            if set(cells[0]) <= set("-: "):
                continue  # 表头分隔行
            if cells[0] == "run_id":
                continue  # 表头
            rows.append(cells)
    return rows


class Checker:
    """对一个交接包执行静态校验，发现项落在 findings。"""

    def __init__(self, packet_path: Path, root: Path | None, ref_check: bool, test_mode: bool):
        self.path = packet_path
        self.root = root
        self.ref_check = ref_check
        self.test_mode = test_mode
        self.findings: list[str] = []
        self._sidecars: dict[str, object] = {}
        self._evidence_root: Path | None = None
        self.window_paths: dict[str, Path] = {}  # run_id → 窗口包文件路径（收尾包递归/绑定用）

    # ---------- 基础工具 ----------

    def add(self, code: str, message: str) -> None:
        self.findings.append(f"{code} {message}")

    def as_str(self, value) -> str:
        return value if isinstance(value, str) else ""

    def evidence_root(self, packet: dict) -> Path | None:
        if self._evidence_root is None:
            ref = self.as_str(packet.get("evidence_root"))
            if ref:
                self._evidence_root = self.resolve_ref(ref) or _sentinel
        return self._evidence_root

    def resolve_ref(self, ref: str) -> Path | None:
        """包目录相对 → --root 相对 的顺序解析本地引用；scheme 引用不解析。"""

        if not ref or "://" in ref:
            return None
        candidate = (self.path.parent / ref).resolve()
        if candidate.exists():
            return candidate
        if self.root is not None:
            alt = (self.root / ref).resolve()
            if alt.exists():
                return alt
        return None

    def resolve_window_ref(self, ref: str) -> Path | None:
        """窗口包引用先按 evidence_root 解析，再退回包目录。"""

        if not ref or "://" in ref:
            return None
        root = self._evidence_root
        if root is not None and root is not _sentinel:
            candidate = (root / ref).resolve()
            if candidate.exists():
                return candidate
        return self.resolve_ref(ref)

    def check_ref(self, field: str, ref, *, windowed: bool = False, packet: dict | None = None) -> None:
        ref = self.as_str(ref)
        if not ref:
            self.add("FIELD", f"{field} 为空")
            return
        if "://" in ref or not self.ref_check:
            return
        if windowed:
            if self.resolve_window_ref(ref) is not None:
                return
            # 入库证据包形态：路径已在哈希清单登记但样本本体在远端（§1.4 登记完整性口径）
            listed = self.load_hashes_listed(
                packet.get("artifact_refs") if isinstance(packet, dict) and isinstance(packet.get("artifact_refs"), dict) else {}
            )
            if listed is not None and ref in listed:
                return
            self.add("REF", f"{field} 引用不可达：{ref}")
            return
        if self.resolve_ref(ref) is None:
            self.add("REF", f"{field} 引用不可达：{ref}")

    def load_sidecar(self, field: str, ref, *, windowed: bool = False) -> object | None:
        if field in self._sidecars:
            return self._sidecars[field]
        ref = self.as_str(ref)
        target = None
        if ref and "://" not in ref:
            resolver = self.resolve_window_ref if windowed else self.resolve_ref
            target = resolver(ref)
        elif ref and self.test_mode:
            target = None  # 测试模式虚拟标识：不作为侧车加载
        if target is None or not target.is_file():
            if ref and "://" not in ref:
                self.add("REF", f"{field} 侧车不可达：{ref}")
            self._sidecars[field] = None
            return None
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            self.add("REF", f"{field} 侧车无法解析：{ref}（{exc}）")
            data = None
        self._sidecars[field] = data
        return data

    # ---------- 信封 ----------

    def check_envelope(self, packet: dict) -> None:
        for key in ENVELOPE_REQUIRED_STRINGS:
            if not self.as_str(packet.get(key)):
                self.add("FIELD", f"信封字段缺失或为空：{key}")
        for key in ENVELOPE_REQUIRED_LISTS:
            if not isinstance(packet.get(key), list):
                self.add("FIELD", f"信封字段必须是列表：{key}")

        if packet.get("schema_version") != SCHEMA_VERSION:
            self.add(
                "FIELD",
                f"schema_version 必须是 {SCHEMA_VERSION}，实际 {packet.get('schema_version')!r}",
            )
        if packet.get("stage") not in STAGES:
            self.add("FIELD", f"stage 必须是 {STAGES} 之一，实际 {packet.get('stage')!r}")
        if packet.get("handoff_status") not in HANDOFF_STATUSES:
            self.add(
                "FIELD",
                f"handoff_status 必须是 {HANDOFF_STATUSES} 之一，"
                f"实际 {packet.get('handoff_status')!r}",
            )
        for key in ("producer_role", "consumer_role"):
            role = packet.get(key)
            if isinstance(role, str) and role and role not in REGISTERED_ROLES:
                self.add("FIELD", f"{key} 不是已登记角色：{role}")

        status = packet.get("handoff_status")
        if status in ("blocked", "needs_review"):
            reasons = packet.get("status_reasons")
            if isinstance(reasons, list) and not reasons:
                self.add("FIELD", f"handoff_status={status} 时 status_reasons 不得为空")
        if status == "ready" and packet.get("evidence_refs") == []:
            self.add("FIELD", "ready 包的 evidence_refs 不得为空列表")

        for index, item in enumerate(packet.get("unknowns") or []):
            if not isinstance(item, dict) or not all(
                self.as_str(item.get(k)) for k in ("missing", "impact", "where_to_get")
            ):
                self.add("FIELD", f"unknowns[{index}] 缺 missing/impact/where_to_get")

        for key in ("input_refs", "output_refs", "evidence_refs"):
            for ref in packet.get(key) or []:
                if isinstance(ref, str):
                    self.check_ref(key, ref)

    # ---------- 准备包 ----------

    def check_preparation(self, packet: dict) -> None:
        for key in ("requirements_ref", "scenario_matrix_ref"):
            self.check_ref(key, packet.get(key, ""))
        slo_refs = packet.get("slo_refs")
        if not isinstance(slo_refs, list) or not slo_refs:
            self.add("FIELD", "slo_refs 必须是非空列表")
        else:
            for ref in slo_refs:
                if isinstance(ref, str):
                    self.check_ref("slo_refs", ref)

        dataset = packet.get("dataset")
        if not isinstance(dataset, dict):
            self.add("FIELD", "dataset 缺失或不是对象")
            dataset = {}
        for key in ("version", "profile", "mix", "access"):
            if not self.as_str(dataset.get(key)):
                self.add("FIELD", f"dataset.{key} 缺失或为空")
        seed = dataset.get("seed")
        if not isinstance(seed, int) or isinstance(seed, bool):
            self.add("FIELD", "dataset.seed 必须是整数")
        for key in ("schema_ref", "manifest_ref", "precheck_ref", "validation_ref"):
            self.check_ref(f"dataset.{key}", dataset.get(key, ""))

        hashes = dataset.get("source_hashes")
        if not isinstance(hashes, dict) or not hashes:
            self.add("FIELD", "dataset.source_hashes 必须是非空对象")
            hashes = {}
        for name, digest in hashes.items():
            if normalize_digest(digest) is None:
                self.add(
                    "FIELD",
                    f"dataset.source_hashes[{name}] 不是 <64hex> 或 sha256:<64hex> 格式",
                )

        script_refs = packet.get("script_refs")
        if not isinstance(script_refs, list) or not script_refs:
            self.add("FIELD", "script_refs 必须是非空列表")
        else:
            for index, item in enumerate(script_refs):
                if not isinstance(item, dict):
                    self.add("FIELD", f"script_refs[{index}] 不是对象")
                    continue
                for key in ("name", "path", "commit_or_hash", "protocol"):
                    if not self.as_str(item.get(key)):
                        self.add("FIELD", f"script_refs[{index}].{key} 缺失或为空")
                if item.get("protocol") not in ("k6", "python-streaming"):
                    self.add(
                        "FIELD",
                        f"script_refs[{index}].protocol 必须是 k6/python-streaming",
                    )
                self.check_ref(f"script_refs[{index}].path", item.get("path", ""))

        checks = packet.get("script_checks")
        if not isinstance(checks, list) or not checks:
            self.add("FIELD", "script_checks 必须是非空列表")
        else:
            for index, item in enumerate(checks):
                if not isinstance(item, dict):
                    self.add("FIELD", f"script_checks[{index}] 不是对象")
                    continue
                for key in ("name", "command", "result", "output_ref"):
                    if not self.as_str(item.get(key)):
                        self.add("FIELD", f"script_checks[{index}].{key} 缺失或为空")
                if item.get("result") not in ("PASS", "FAIL"):
                    self.add("FIELD", f"script_checks[{index}].result 必须是 PASS/FAIL")

        self.check_v01(packet)
        self.check_v02(packet)

    def check_v01(self, packet: dict) -> None:
        """V01：数据绑定与场景矩阵一致；本地可解析源文件实算哈希（双记法归一）。"""

        matrix = self.load_sidecar("scenario_matrix_ref", packet.get("scenario_matrix_ref", ""))
        if isinstance(matrix, dict):
            binding = matrix.get("dataset_binding")
            dataset = packet.get("dataset") if isinstance(packet.get("dataset"), dict) else {}
            if not isinstance(binding, dict):
                self.add("FIELD", "场景矩阵快照缺 dataset_binding")
            else:
                mismatches = []
                for key in ("version", "profile", "mix", "access"):
                    if key in binding and dataset.get(key) != binding.get(key):
                        mismatches.append(
                            f"dataset.{key}（矩阵 {binding.get(key)!r}，准备包 {dataset.get(key)!r}）"
                        )
                if "seed" in binding and dataset.get("seed") != binding.get("seed"):
                    mismatches.append(
                        f"dataset.seed（矩阵 {binding.get('seed')!r}，准备包 {dataset.get('seed')!r}）"
                    )
                if mismatches:
                    detail = "；".join(mismatches)
                    if packet.get("handoff_status") == "ready":
                        self.add(
                            "V01",
                            f"数据绑定与场景矩阵不一致却标 ready：{detail}；"
                            "不得进入正式窗口或混用运行集合，交接应为 blocked",
                        )
                    elif not packet.get("status_reasons"):
                        self.add("V01", f"数据绑定不一致但 status_reasons 未写明：{detail}")

        hashes = packet.get("dataset") if isinstance(packet.get("dataset"), dict) else {}
        ready = packet.get("handoff_status") == "ready"
        for name, digest in (hashes.get("source_hashes") or {}).items():
            expected = normalize_digest(digest)
            if expected is None:
                continue
            target = self.resolve_ref(name)
            if target is None or not target.is_file():
                if ready:
                    self.add(
                        "V01",
                        f"dataset.source_hashes[{name}] 指向的源文件不可本地核验；"
                        "准备包 ready 须数据源文件本地可读可实算（对抗复验 #2 收紧）",
                    )
                continue  # 非 ready：登记值与清单互对由数据侧流程负责
            if expected not in file_sha_variants(target):
                self.add(
                    "V01",
                    f"dataset.source_hashes[{name}] 与本地文件实算哈希不符"
                    f"（登记 {expected[:12]}…）；有效格式但哈希错误，交接应为 blocked",
                )

        # 对抗复验 #2 收紧：ready 时预检/校验/清单引用不得是仅归档标识（测试模式除外）
        if ready and not self.test_mode:
            for key in ("precheck_ref", "validation_ref", "schema_ref", "manifest_ref"):
                ref = self.as_str(hashes.get(key))
                if ref and "://" in ref:
                    self.add(
                        "V01",
                        f"dataset.{key} 仅为归档标识（{ref}）；准备包 ready 须预检/校验记录"
                        "与数据清单本地可读（测试模式例外）",
                    )

        # 对抗复验 #2（第二轮）收紧：预检/校验引用须是「结果记录」而非程序入口，
        # 且记录内容声明通过；profile/version 与源清单核对
        self.check_preparation_records(hashes, ready)
        self.check_dataset_against_source_manifest(hashes)

    def check_preparation_records(self, dataset: dict, ready: bool) -> None:
        for key in ("precheck_ref", "validation_ref"):
            ref = self.as_str(dataset.get(key))
            if not ref or "://" in ref:
                continue
            target = self.resolve_ref(ref)
            if target is None or not target.is_file():
                continue  # 不可达已由 check_ref 登记
            if target.suffix.lower() in PROGRAM_EXTENSIONS:
                self.add(
                    "V01",
                    f"dataset.{key} 指向程序入口（{ref}）；须引用预检/校验的"
                    "结果记录而非脚本本身（对抗复验 #2 收紧）",
                )
                continue
            if not ready:
                continue
            try:
                content = target.read_text(encoding="utf-8", errors="replace")[:8192]
            except OSError:
                continue
            if "FAIL" in content:
                self.add("V01", f"dataset.{key} 引用的记录声明失败（含 FAIL）：{ref}")
            elif "PASS" not in content:
                self.add(
                    "V01",
                    f"dataset.{key} 引用的记录未声明通过（不含 PASS）：{ref}；"
                    "可读不等于已执行且通过（对抗复验 #2 收紧）",
                )

    def check_dataset_against_source_manifest(self, dataset: dict) -> None:
        """profile 与 version 须能对上所引源清单（对抗复验 #2 第二轮收紧）。"""

        for key in ("schema_ref", "manifest_ref"):
            ref = self.as_str(dataset.get(key))
            if not ref or "://" in ref:
                continue
            target = self.resolve_ref(ref)
            if target is None or not target.is_file():
                continue
            version = self.as_str(dataset.get("version"))
            if version and version != target.parent.name:
                self.add(
                    "V01",
                    f"dataset.version={version!r} 与 {key} 所在目录"
                    f"（{target.parent.name!r}）不符",
                )
            if target.suffix.lower() != ".json":
                continue
            try:
                source_manifest = json.loads(target.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            profiles = source_manifest.get("profiles") if isinstance(source_manifest, dict) else None
            profile = self.as_str(dataset.get("profile"))
            if isinstance(profiles, dict) and profiles and profile and profile not in profiles:
                self.add(
                    "V01",
                    f"dataset.profile={profile!r} 不在源清单 profiles 键集"
                    f"（{sorted(profiles)}）内（对抗复验 #2 收紧）",
                )

    def check_v02(self, packet: dict) -> None:
        failed = [
            item
            for item in (packet.get("script_checks") or [])
            if isinstance(item, dict) and item.get("result") == "FAIL"
        ]
        if not failed:
            return
        names = "、".join(self.as_str(item.get("name")) or "<未命名>" for item in failed)
        missing_output = [item for item in failed if not self.as_str(item.get("output_ref"))]
        if packet.get("handoff_status") != "blocked":
            self.add(
                "V02",
                f"脚本检查失败（{names}）但 handoff_status 不是 blocked；"
                "保留失败输出与脚本版本，不得通过改黄金预期掩盖失败",
            )
        if missing_output:
            self.add("FIELD", f"失败的 script_checks 缺 output_ref：{names}")
        reasons = packet.get("status_reasons")
        if isinstance(reasons, list) and not reasons:
            self.add("FIELD", "脚本检查失败但 status_reasons 为空")

    # ---------- 窗口包 ----------

    def check_window(self, packet: dict) -> None:
        for key in (
            "run_id",
            "scenario_id",
            "preparation_packet_ref",
            "manifest_ref",
            "environment_fingerprint",
            "dataset_fingerprint",
            "script_fingerprint",
            "evidence_root",
            "provider",
            "streaming_mode",
        ):
            if not self.as_str(packet.get(key)):
                self.add("FIELD", f"窗口包字段缺失或为空：{key}")
        self.check_ref("evidence_root", packet.get("evidence_root", ""))
        self.evidence_root(packet)  # 预解析锚点
        self.check_ref("preparation_packet_ref", packet.get("preparation_packet_ref", ""))
        self.check_ref("manifest_ref", packet.get("manifest_ref", ""), windowed=True)

        window = packet.get("measured_window")
        if not isinstance(window, dict) or not self.as_str(window.get("start")) or not self.as_str(window.get("end")):
            self.add("FIELD", "measured_window 必须含 start/end")

        artifacts = packet.get("artifact_refs")
        if not isinstance(artifacts, dict):
            self.add("FIELD", "artifact_refs 缺失或不是对象")
            artifacts = {}
        for key in WINDOW_REQUIRED_ARTIFACTS:
            if key not in artifacts:
                self.add("FIELD", f"artifact_refs.{key} 缺失")
        for key, ref in artifacts.items():
            if isinstance(ref, str) and ref:
                self.check_ref(f"artifact_refs.{key}", ref, windowed=True, packet=packet)

        gate = packet.get("gate")
        if not isinstance(gate, dict) or gate.get("verdict") not in GATE_VERDICTS:
            self.add(
                "FIELD",
                f"gate.verdict 必须是 {GATE_VERDICTS} 之一，实际 {gate!r}",
            )
            gate = {}
        reason_codes = gate.get("reason_codes")
        if not isinstance(reason_codes, list) or not all(
            isinstance(code, str) for code in reason_codes
        ):
            self.add("FIELD", "gate.reason_codes 必须是字符串数组")
            reason_codes = None
        if gate.get("verdict") in ("FAIL", "NOT_VERIFIED"):
            if not reason_codes:
                self.add(
                    "FIELD",
                    f"gate.verdict={gate.get('verdict')} 时 gate.reason_codes 必须非空"
                    "（原样引用 run.json）",
                )
            if not self.as_str(gate.get("source_path")):
                self.add("FIELD", f"gate.verdict={gate.get('verdict')} 时 gate.source_path 必填")

        contamination = packet.get("contamination")
        if not isinstance(contamination, dict) or "detected" not in contamination:
            self.add("FIELD", "contamination.detected 缺失")
        for key in ("monitoring_gaps", "window_notes"):
            if not isinstance(packet.get(key), list):
                self.add("FIELD", f"窗口包字段必须是列表：{key}")
        if not isinstance(packet.get("excluded_from_baseline"), bool):
            self.add("FIELD", "excluded_from_baseline 必须是布尔值")

        self.check_injection_expectation(packet)
        self.check_v03(packet)
        self.check_v04(packet)
        self.check_v05(packet)
        self.check_run_crosscheck(packet)

    def check_injection_expectation(self, packet: dict) -> None:
        """故障豁免登记（方案 B13）：缺失不报错（向后兼容旧包），存在则校验结构。"""
        expectation = packet.get("injection_expectation")
        if expectation is None:
            return
        if not isinstance(expectation, dict):
            self.add("FIELD", "injection_expectation 必须是对象")
            return
        for key in ("target", "boundary"):
            if not self.as_str(expectation.get(key)):
                self.add("FIELD", f"injection_expectation.{key} 缺失或为空")
        window = expectation.get("window")
        if isinstance(window, dict):
            if not self.as_str(window.get("start")) or not self.as_str(window.get("end")):
                self.add("FIELD", "injection_expectation.window 必须含 start/end")
        elif not self.as_str(window):
            self.add("FIELD", "injection_expectation.window 必须是 {start,end} 或非空字符串")
        signals = expectation.get("expected_signals")
        if not isinstance(signals, list) or not all(
            isinstance(item, str) and item for item in signals
        ):
            self.add("FIELD", "injection_expectation.expected_signals 必须是非空字符串数组")

    def check_v03(self, packet: dict) -> None:
        approval_ref = self.as_str(packet.get("approval_ref"))
        if not approval_ref:
            if packet.get("handoff_status") == "ready":
                self.add(
                    "V03",
                    "缺本窗口人工授权（approval_ref 为空）却标 ready；"
                    "发压入口不应启动，交接应为 blocked 并记录拒绝原因",
                )
            return
        self.check_ref("approval_ref", approval_ref)
        approval = self.load_sidecar("approval_ref", approval_ref)
        if not isinstance(approval, dict):
            return
        if approval.get("approved") is not True:
            if packet.get("handoff_status") == "ready":
                self.add("V03", "授权记录未批准（approved!=true）却标 ready")
            return
        if approval.get("run_id") != packet.get("run_id") and packet.get("handoff_status") == "ready":
            self.add(
                "V03",
                f"授权记录属于其他运行（{approval.get('run_id')!r}），"
                f"与本窗口 {packet.get('run_id')!r} 不匹配却标 ready",
            )

    def check_v04(self, packet: dict) -> None:
        contamination = packet.get("contamination")
        if not isinstance(contamination, dict) or contamination.get("detected") is not True:
            return
        problems = []
        if packet.get("excluded_from_baseline") is not True:
            problems.append("excluded_from_baseline 未置 true")
        if packet.get("handoff_status") == "ready":
            problems.append("受染窗口标 ready")
        if problems:
            self.add(
                "V04",
                "测量窗受染但处置不当（" + "；".join(problems) + "）；"
                "标记受染并停止作为正式基线/验收输入，原始证据保留",
            )

    def check_v05(self, packet: dict) -> None:
        gate = packet.get("gate") if isinstance(packet.get("gate"), dict) else {}
        verdict = gate.get("verdict")
        artifacts = packet.get("artifact_refs") if isinstance(packet.get("artifact_refs"), dict) else {}
        missing = [key for key in WINDOW_REQUIRED_ARTIFACTS if not self.as_str(artifacts.get(key))]
        reasons = packet.get("status_reasons")
        has_reasons = isinstance(reasons, list) and bool(reasons)
        if verdict == "NOT_VERIFIED":
            if packet.get("excluded_from_baseline") is not True:
                self.add("V05", "gate=NOT_VERIFIED 但 excluded_from_baseline 未置 true")
            if packet.get("handoff_status") == "ready":
                self.add(
                    "V05",
                    "NOT_VERIFIED 窗口标 ready；按 002 契约保持 NOT_VERIFIED，"
                    "交接应为 blocked/needs_review 并注明缺证与补证路径",
                )
            if missing and not has_reasons:
                self.add(
                    "V05",
                    f"证据引用缺失（{('、'.join(missing))}）但 status_reasons 未写缺证与补证路径",
                )
        if verdict == "PASS" and missing:
            self.add(
                "V05",
                f"gate=PASS 但必需证据引用缺失（{('、'.join(missing))}）；"
                "证据不完整时按 002 应为 NOT_VERIFIED，不得宣称通过",
            )

    def check_run_crosscheck(self, packet: dict) -> None:
        """§1.4 与真实运行产物只读比对；测试模式用快照侧车。"""

        artifacts = packet.get("artifact_refs") if isinstance(packet.get("artifact_refs"), dict) else {}
        summary = self.load_sidecar("artifact_refs.summary_run", artifacts.get("summary_run"), windowed=True)
        manifest = self.load_sidecar("manifest_ref", packet.get("manifest_ref", ""), windowed=True)

        run_id = packet.get("run_id")
        for name, sidecar in (("summary/run.json", summary), ("manifest.json", manifest)):
            if isinstance(sidecar, dict) and sidecar.get("run_id") != run_id:
                self.add(
                    "V05",
                    f"run_id 与 {name} 不一致（产物 {sidecar.get('run_id')!r}，"
                    f"交接包 {run_id!r}）；运行身份不符不得 ready",
                )

        # 第三轮对抗 #2 收紧：提供方与流式口径先对运行清单核对，再供下游互核
        if isinstance(manifest, dict):
            target_version = manifest.get("target_version")
            manifest_provider = (
                target_version.get("provider") if isinstance(target_version, dict) else None
            )
            packet_provider = self.as_str(packet.get("provider"))
            if manifest_provider and packet_provider and packet_provider != manifest_provider:
                self.add(
                    "V05",
                    f"provider={packet_provider!r} 与运行清单 target_version.provider="
                    f"{manifest_provider!r} 不符；提供方口径不可自述（对抗复验 #2 收紧）",
                )
            scenario = self.as_str(manifest.get("scenario")).lower()
            streaming = self.as_str(packet.get("streaming_mode"))
            if scenario and streaming:
                k6_family = scenario.startswith(("b0", "c1", "s1", "e1", "e2", "recovery"))
                stream_family = "stream" in scenario or scenario.startswith("b0s")
                if k6_family and not stream_family and "非流式" not in streaming:
                    self.add(
                        "V05",
                        f"streaming_mode={streaming!r} 与运行场景 {scenario!r} 的测量入口不符"
                        "（k6 场景族为非流式口径；对抗复验 #2 收紧）",
                    )
                if stream_family and ("流式" not in streaming or "非流式" in streaming):
                    self.add(
                        "V05",
                        f"streaming_mode={streaming!r} 与运行场景 {scenario!r} 的测量入口不符"
                        "（流式基准场景为流式口径；对抗复验 #2 收紧）",
                    )

        if isinstance(summary, dict):
            actual = (summary.get("windows_actual") or {}).get("measured") or {}
            declared = packet.get("measured_window") if isinstance(packet.get("measured_window"), dict) else {}
            for edge in ("start", "end"):
                if actual.get(edge) is not None and declared.get(edge) != actual.get(edge):
                    self.add(
                        "V05",
                        f"measured_window.{edge} 与 run.json 的 windows_actual.measured 不符"
                        f"（产物 {actual.get(edge)!r}，交接包 {declared.get(edge)!r}）；"
                        "测量窗取产物原值，伪造或不符不得 ready",
                    )
            actual_gate = summary.get("gate") if isinstance(summary.get("gate"), dict) else {}
            declared_gate = packet.get("gate") if isinstance(packet.get("gate"), dict) else {}
            if actual_gate.get("verdict") is not None and actual_gate.get("verdict") != declared_gate.get("verdict"):
                self.add(
                    "V05",
                    f"gate.verdict 与 run.json 不一致（产物 {actual_gate.get('verdict')!r}，"
                    f"交接包 {declared_gate.get('verdict')!r}）；门禁只可原样引用",
                )
            actual_codes = actual_gate.get("reason_codes")
            if isinstance(actual_codes, list) and actual_codes != declared_gate.get("reason_codes"):
                self.add(
                    "V05",
                    f"gate.reason_codes 与 run.json 不一致（产物 {actual_codes}，"
                    f"交接包 {declared_gate.get('reason_codes')}）；原因码只可原样引用",
                )
            required = summary.get("required_safety_evidence")
            hashes_listed = self.load_hashes_listed(artifacts)
            if isinstance(required, list) and hashes_listed is not None:
                unregistered = [
                    item for item in required if self.as_str(item) not in hashes_listed
                ]
                if unregistered:
                    self.add(
                        "V05",
                        f"必需安全证据未在哈希清单登记：{('、'.join(map(str, unregistered)))}；"
                        "安全证据缺失按 002 保持 NOT_VERIFIED，不得 ready",
                    )

        self.verify_pack_integrity(artifacts)

        core_missing = []
        for key in WINDOW_CORE_ARTIFACTS:
            ref = self.as_str(artifacts.get(key))
            if not ref:
                continue
            if "://" in ref:
                if not self.test_mode:
                    core_missing.append(f"{key}（仅归档标识，不可本地读取）")
            elif self.resolve_window_ref(ref) is None:
                core_missing.append(f"{key}（不可达）")
        if core_missing and packet.get("handoff_status") == "ready":
            self.add(
                "V05",
                f"核心证据不可本地读取：{('；'.join(core_missing))}；"
                "仅有不可读取的归档标识时不允许标 ready",
            )

    def load_hashes_listed(self, artifacts: dict) -> dict[str, str] | None:
        ref = self.as_str(artifacts.get("hashes"))
        if not ref:
            return None
        target = self.resolve_window_ref(ref)
        if target is None or not target.is_file():
            return None
        try:
            return parse_sha256_list(target.read_text(encoding="utf-8"))
        except OSError:
            return None

    def verify_pack_integrity(self, artifacts: dict):
        """证据包完整性（§1.4/§1.5）：按目录分型分别校验清单。

        - 入库证据包（目录含 NAVIGATION.md）：`evidence.sha256` 必须存在、可解析、
          非空且逐件双口径实算相符；缺失/空白/坏行一律 V05。
        - 运行目录（含 manifest.json 无 NAVIGATION.md）：只要求 `hashes.sha256`
          存在且有效（运行冻结即生成）；`evidence.sha256` 为归档产物，不要求存在，
          存在则同样核验。
        - `artifact_refs.hashes` 指定的清单始终按引用核验（替换/篡改清单不放过）。
        """

        root = self._evidence_root
        if root is None or root is _sentinel or not root.is_dir():
            return
        is_archived = (root / "NAVIGATION.md").is_file()
        is_run_dir = (root / "manifest.json").is_file()

        # 按窗口包 artifact_refs.hashes 指定的清单核验（可能是被篡改/替换的清单文件）
        ref_listed = self.load_hashes_listed(artifacts)
        if ref_listed is not None:
            for rel_path, digest in ref_listed.items():
                target = (root / rel_path).resolve()
                if not target.is_file():
                    continue  # 远端项按登记完整性
                if digest not in file_sha_variants(target):
                    self.add(
                        "V05",
                        f"证据包哈希不符：{rel_path}（清单 {digest[:12]}…）；"
                        "证据损坏按 002 保持 NOT_VERIFIED，不得 ready",
                    )
        elif self.as_str(artifacts.get("hashes")) and "://" not in self.as_str(artifacts.get("hashes")):
            target = self.resolve_window_ref(self.as_str(artifacts.get("hashes")))
            if target is not None and target.is_file():
                self.add("V05", "artifact_refs.hashes 清单不可解析；清单无效视同缺失")

        # 运行目录底线：hashes.sha256 必须有效（缺失/空/坏均拦）
        if is_run_dir:
            run_list = root / "hashes.sha256"
            run_listed = None
            if run_list.is_file():
                try:
                    run_listed = parse_sha256_list(run_list.read_text(encoding="utf-8"))
                except OSError:
                    run_listed = None
            if run_listed is None or not run_listed:
                self.add(
                    "V05",
                    "运行目录缺 hashes.sha256 或清单空白/不可解析；"
                    "运行冻结即生成，缺清单不得 ready",
                )
            else:
                self._verify_listed_files(root, run_listed, "hashes.sha256", require_local=False)

        # 入库证据包：evidence.sha256 强制且逐件本地核验
        if is_archived:
            ev_file = root / "evidence.sha256"
            if not ev_file.is_file():
                self.add(
                    "V05",
                    "入库证据包缺 evidence.sha256（NAVIGATION.md 标识归档形态）；"
                    "防篡改核验不可用，不得 ready（对抗复验 #1 收紧）",
                )
            else:
                try:
                    ev_listed = parse_sha256_list(ev_file.read_text(encoding="utf-8"))
                except OSError:
                    ev_listed = None
                if ev_listed is None or not ev_listed:
                    self.add(
                        "V05",
                        "evidence.sha256 空白或不可解析；清单无效视同缺失（对抗复验 #1 收紧）",
                    )
                else:
                    self._verify_listed_files(root, ev_listed, "evidence.sha256", require_local=True)
        else:
            # 运行目录形态：evidence.sha256 不要求，但若存在则核验
            ev_file = root / "evidence.sha256"
            if ev_file.is_file():
                try:
                    ev_listed = parse_sha256_list(ev_file.read_text(encoding="utf-8"))
                except OSError:
                    ev_listed = None
                if ev_listed:
                    self._verify_listed_files(root, ev_listed, "evidence.sha256", require_local=True)

    def _verify_listed_files(self, root: Path, listed: dict[str, str], list_name: str, require_local: bool) -> None:
        for rel_path, digest in listed.items():
            target = (root / rel_path).resolve()
            if not target.is_file():
                if require_local:
                    self.add(
                        "V05",
                        f"入库证据包缺件：{rel_path}（{list_name} 已登记但本地缺失）",
                    )
                continue
            if digest not in file_sha_variants(target):
                self.add(
                    "V05",
                    (f"入库证据包篡改或损坏：{rel_path} 与 {list_name} 不符" if require_local else
                     f"证据包哈希不符：{rel_path}（{list_name} {digest[:12]}…）")
                    + "；改产物留旧清单不得通过",
                )

    # ---------- 收尾包 ----------

    def check_closeout(self, packet: dict) -> None:
        run_set = packet.get("run_set_refs")
        if not isinstance(run_set, list) or not run_set:
            self.add("FIELD", "run_set_refs 必须是非空列表")
            run_set = []
        windows: dict[str, dict] = {}
        for index, ref in enumerate(run_set):
            if not self.as_str(ref):
                self.add("FIELD", f"run_set_refs[{index}] 为空")
                continue
            self.check_ref(f"run_set_refs[{index}]", ref)
            window_packet = self.load_sidecar(f"run_set_refs[{index}]", ref)
            if not isinstance(window_packet, dict):
                continue
            if window_packet.get("stage") != "window":
                self.add("FIELD", f"run_set_refs[{index}] 不是窗口包：{ref}")
                continue
            # 对抗复验 #3 收紧：收尾包递归复验所引窗口包，坏窗连带拦截
            resolved = self.resolve_ref(self.as_str(ref))
            if resolved is not None and resolved.is_file():
                sub = Checker(resolved, self.root, self.ref_check, self.test_mode)
                for finding in sub.run():
                    self.add(finding.split(" ", 1)[0], f"run_set_refs[{index}]（{self.as_str(ref)}）连带复核：{finding.split(' ', 1)[1] if ' ' in finding else finding}")
            run_id = window_packet.get("run_id")
            if isinstance(run_id, str) and run_id:
                windows[run_id] = window_packet
                if resolved is not None:
                    self.window_paths[run_id] = resolved

        steps = packet.get("resar_step_refs")
        if not isinstance(steps, dict) or any(
            key not in steps for key in ("S1", "S2", "S3", "S4", "S5", "S6", "S7")
        ):
            self.add("FIELD", "resar_step_refs 必须含 S1—S7 七键（不适用的置 null）")
        for key, ref in (steps or {}).items():
            if isinstance(ref, str) and ref:
                self.check_ref(f"resar_step_refs.{key}", ref)

        statuses = packet.get("analysis_status")
        if not isinstance(statuses, list) or not statuses:
            self.add("FIELD", "analysis_status 必须是非空列表")
        else:
            for index, item in enumerate(statuses):
                if not isinstance(item, dict):
                    self.add("FIELD", f"analysis_status[{index}] 不是对象")
                    continue
                if item.get("status") not in ANALYSIS_STEP_STATUSES:
                    self.add(
                        "FIELD",
                        f"analysis_status[{index}].status 必须是 {ANALYSIS_STEP_STATUSES} 之一",
                    )
                if not self.as_str(item.get("basis")):
                    self.add("FIELD", f"analysis_status[{index}].basis 缺失")

        candidates = packet.get("defect_candidates")
        if not isinstance(candidates, list):
            self.add("FIELD", "defect_candidates 必须是列表")
        limits = packet.get("report_limits")
        if not isinstance(limits, dict) or not all(
            self.as_str(limits.get(key))
            for key in ("data_version", "environment", "mock_or_provider", "streaming")
        ):
            self.add(
                "FIELD",
                "report_limits 四项（data_version/environment/mock_or_provider/streaming）必填",
            )
        self.check_ref("report_draft_ref", packet.get("report_draft_ref", ""))
        self.check_ref("gate_claims_ref", packet.get("gate_claims_ref", ""))
        self.check_ref("comparability_review_ref", packet.get("comparability_review_ref", ""))

        self.check_v06(packet, windows)
        self.check_v09(packet, windows)
        self.check_v10(packet, windows)

    def check_v06(self, packet: dict, windows: dict[str, dict]) -> None:
        """V06：报告草稿门禁表、宣称快照与窗口包三方核对，保留原门禁与原因码。"""

        claims_doc = self.load_sidecar("gate_claims_ref", packet.get("gate_claims_ref", ""))
        claims: list = []
        if isinstance(claims_doc, dict):
            claims = claims_doc.get("gate_claims") or []
            if not isinstance(claims, list):
                self.add("FIELD", "门禁宣称快照缺 gate_claims 数组")
                claims = []
        elif claims_doc is None and self.as_str(packet.get("gate_claims_ref")):
            return  # 侧车不可达已由 load_sidecar 登记

        draft_path = None
        draft_ref = self.as_str(packet.get("report_draft_ref"))
        if draft_ref and "://" not in draft_ref:
            draft_path = self.resolve_ref(draft_ref)
        if draft_path is None or not draft_path.is_file():
            if draft_ref and "://" not in draft_ref:
                self.add("REF", f"report_draft_ref 指向的草稿不可达：{draft_ref}")
            draft_rows: list[list[str]] = []
        else:
            try:
                draft_rows = parse_gate_table(draft_path.read_text(encoding="utf-8"))
            except OSError as exc:
                self.add("REF", f"报告草稿无法读取：{draft_ref}（{exc}）")
                draft_rows = []
            if not draft_rows:
                self.add(
                    "FIELD",
                    "报告草稿缺固定「逐运行门禁表」（执行结果节须含 "
                    "| run_id | gate.verdict | reason_codes | 逐行）",
                )

        # 对抗复验 #5（第二轮）收紧：草稿门禁表同一运行多行（矛盾行）不得被字典覆盖
        seen_rows: set[str] = set()
        for row in draft_rows:
            if row[0] in seen_rows:
                self.add(
                    "V06",
                    f"报告草稿门禁表含运行 {row[0]} 的重复行；矛盾行不得静默覆盖（对抗复验 #5 收紧）",
                )
            seen_rows.add(row[0])
        draft_map = {row[0]: row for row in draft_rows}
        claimed_ids = set()
        for index, claim in enumerate(claims):
            if not isinstance(claim, dict):
                continue
            run_id = claim.get("run_id")
            claimed_ids.add(self.as_str(run_id))
            window = windows.get(run_id)
            if window is None:
                self.add(
                    "FIELD",
                    f"gate_claims[{index}] 引用的运行不在 run_set_refs 内：{run_id!r}",
                )
                continue
            gate = window.get("gate") if isinstance(window.get("gate"), dict) else {}
            actual = gate.get("verdict")
            if claim.get("claimed_gate") != actual:
                self.add(
                    "V06",
                    f"快照把运行 {run_id} 的门禁写成 {claim.get('claimed_gate')!r}；"
                    f"原门禁 {actual}（reason_codes={gate.get('reason_codes')}）保留，"
                    "校验失败退回复核",
                )
                continue
            # 对抗复验 #4 收紧：草稿原因码列与窗口包 reason_codes 逐项核对
            row = draft_map.get(self.as_str(run_id))
            if row is not None:
                cell = row[2] if len(row) > 2 else ""
                cell_norm = "" if cell in ("—", "-", "") else cell
                draft_codes = (
                    [c.strip() for c in re.split(r"[,，、;；]", cell_norm) if c.strip()]
                    if cell_norm else []
                )
                window_codes = [self.as_str(c) for c in (gate.get("reason_codes") or [])]
                if draft_codes != window_codes:
                    self.add(
                        "V06",
                        f"草稿门禁表原因码与窗口包不符：运行 {run_id} 草稿写 {cell!r}，"
                        f"窗口包 reason_codes={window_codes}（对抗复验 #4 收紧）",
                    )

        # 对抗复验 #4 收紧：快照/草稿同时遗漏 run_set 运行也必须拦截
        for run_id in windows:
            if run_id not in claimed_ids:
                self.add(
                    "V06",
                    f"快照未宣称运行 {run_id}（run_set 已收录）；三方核对要求快照、"
                    "草稿与窗口包覆盖同一运行集合，同时遗漏不得通过",
                )

        # 草稿门禁表 ↔ 快照三方核对
        for claim in claims:
            if not isinstance(claim, dict):
                continue
            run_id = self.as_str(claim.get("run_id"))
            if not run_id:
                continue
            if run_id not in draft_map:
                self.add(
                    "V06",
                    f"报告草稿门禁表缺运行 {run_id} 的行（快照已宣称），三方不一致",
                )
            elif (draft_map[run_id][1] if len(draft_map[run_id]) > 1 else "") != self.as_str(claim.get("claimed_gate")):
                self.add(
                    "V06",
                    f"报告草稿门禁表与快照不一致：运行 {run_id} 草稿写 "
                    f"{draft_map[run_id][1]!r}，快照写 {claim.get('claimed_gate')!r}",
                )
        for run_id in draft_map:
            if not any(
                isinstance(claim, dict) and claim.get("run_id") == run_id for claim in claims
            ):
                self.add(
                    "V06",
                    f"报告草稿门禁表含快照未宣称的运行 {run_id}，三方不一致",
                )

    @staticmethod
    def _is_under(path: Path, ancestor: Path) -> bool:
        try:
            path.relative_to(ancestor)
            return True
        except ValueError:
            return False

    def check_v09(self, packet: dict, windows: dict[str, dict]) -> None:
        for index, item in enumerate(packet.get("defect_candidates") or []):
            if not isinstance(item, dict):
                self.add("FIELD", f"defect_candidates[{index}] 不是对象")
                continue
            prefix = f"defect_candidates[{index}]"
            cid = self.as_str(item.get("candidate_id")) or "?"
            if not self.as_str(item.get("candidate_id")):
                self.add("FIELD", f"{prefix}.candidate_id 缺失")
            run_id = item.get("run_id")
            if not run_id:
                self.add("V09", f"{prefix}（{cid}）缺运行编号，拒绝入正式问题清单")
            elif windows and run_id not in windows:
                self.add(
                    "V09",
                    f"{prefix}（{cid}）证据指向集合外运行 {run_id!r}；退回补证，保留候选状态",
                )
            if not self.as_str(item.get("reproduce_condition")):
                self.add("V09", f"{prefix}（{cid}）缺复现条件，拒绝入正式问题清单")
            evidence = self.as_str(item.get("evidence_path"))
            if not evidence:
                self.add("V09", f"{prefix}（{cid}）缺证据路径，拒绝入正式问题清单")
            elif "://" in evidence:
                if not self.test_mode:
                    self.add(
                        "V09",
                        f"{prefix}（{cid}）证据路径仅为归档标识且不可本地核验：{evidence}",
                    )
            else:
                resolved = self.resolve_ref(evidence)
                if self.ref_check and resolved is None:
                    self.add("V09", f"{prefix}（{cid}）证据路径不可达：{evidence}；断链证据不入正式清单")
                # 对抗复验 #5 收紧：证据文件归属的运行须与候选 run_id 一致；
                # 且必须落在本集合某个窗口包的证据锚点内（锚点外一律拒绝）
                if resolved is not None:
                    owner_id = None
                    for candidate_id, window in windows.items():
                        root_ref = self.as_str(window.get("evidence_root"))
                        if not root_ref:
                            continue
                        owner_path = self.window_paths.get(candidate_id)
                        base = owner_path.parent if owner_path is not None else self.path.parent
                        root_path = (base / root_ref).resolve()
                        if root_path.is_dir() and self._is_under(resolved, root_path):
                            owner_id = candidate_id
                            break
                    if owner_id is None:
                        self.add(
                            "V09",
                            f"{prefix}（{cid}）证据路径 {evidence} 不属于本集合任何运行的"
                            "证据锚点；缺陷证据须取自所属运行的证据目录（对抗复验 #3 收紧）",
                        )
                    elif owner_id != run_id:
                        self.add(
                            "V09",
                            f"{prefix}（{cid}）证据归属运行 {owner_id} 的证据锚点，"
                            f"与候选运行编号 {run_id!r} 不符；证据须绑定所属运行",
                        )
            if item.get("category") not in DEFECT_CATEGORIES:
                self.add("FIELD", f"{prefix}.category 必须是问题清单四类 A/B/C/D")
            if item.get("candidate_status") != "candidate":
                self.add(
                    "FIELD",
                    f"{prefix}.candidate_status 必须保持 candidate（审定由主智能体与人工完成）",
                )

    def check_v10(self, packet: dict, windows: dict[str, dict]) -> None:
        """V10：可比性逐运行登记与分组纯度；审定记录未附不得宣称交付。"""

        review = self.load_sidecar(
            "comparability_review_ref", packet.get("comparability_review_ref", "")
        )
        if isinstance(review, dict):
            rows = review.get("runs")
            if not isinstance(rows, list) or not rows:
                self.add("FIELD", "可比性记录缺逐运行 runs 数组")
                rows = []
            by_run: dict[str, dict] = {}
            for index, row in enumerate(rows):
                if not isinstance(row, dict):
                    self.add("FIELD", f"comparability.runs[{index}] 不是对象")
                    continue
                for key in CALIBER_FIELDS:
                    if not self.as_str(row.get(key)):
                        self.add(
                            "FIELD",
                            f"comparability.runs[{index}].{key} 缺失（逐运行五口径必填）",
                        )
                run_id = self.as_str(row.get("run_id"))
                if run_id:
                    by_run[run_id] = row
            for run_id in windows:
                if run_id not in by_run:
                    self.add(
                        "V10",
                        f"可比性记录缺运行 {run_id} 的逐运行口径登记；"
                        "未登记口径的运行不得进入比较",
                    )
            groups: dict[str, set[tuple]] = {}
            for run_id, row in by_run.items():
                group = self.as_str(row.get("group"))
                if not group:
                    self.add("V10", f"可比性记录中运行 {run_id} 未分组")
                    continue
                caliber = tuple(self.as_str(row.get(key)) for key in CALIBER_FIELDS)
                groups.setdefault(group, set()).add(caliber)
            for group, calibers in groups.items():
                if len(calibers) > 1:
                    self.add(
                        "V10",
                        f"口径分组 {group!r} 内混入不同口径（{len(calibers)} 种）；"
                        "不同组只分组呈现，不得合并统计",
                    )
            for run_id, window in windows.items():
                if window.get("excluded_from_baseline") is True:
                    row = by_run.get(run_id)
                    if row is not None and not self.as_str(row.get("exclusion_reason")):
                        self.add(
                            "V10",
                            f"运行 {run_id} 被排除基线但可比性记录未写排除理由",
                        )

            # 对抗复验 #6 / 第二轮 #4 收紧：登记值与窗口包口径四向核对，
            # 不允许「登记+报告自述一致但与运行产物不符」
            for run_id, window in windows.items():
                row = by_run.get(run_id)
                if row is None:
                    continue
                data_fp = self.as_str(window.get("dataset_fingerprint"))
                row_data = self.as_str(row.get("data_version"))
                if data_fp and row_data and not (
                    data_fp == row_data or data_fp.startswith(row_data + "/")
                ):
                    self.add(
                        "V10",
                        f"运行 {run_id} 可比性登记 data_version {row_data!r} 与窗口数据指纹"
                        f" {data_fp!r} 不符（严格口径段前缀）",
                    )
                env_fp = self.as_str(window.get("environment_fingerprint"))
                row_env = self.as_str(row.get("environment"))
                if env_fp and row_env and row_env not in env_fp and env_fp not in row_env:
                    self.add(
                        "V10",
                        f"运行 {run_id} 可比性登记 environment {row_env!r} 与窗口环境指纹"
                        f" {env_fp!r} 不符（对抗复验 #6 收紧）",
                    )
                window_provider = self.as_str(window.get("provider"))
                row_provider = self.as_str(row.get("provider"))
                if window_provider and row_provider and row_provider != window_provider:
                    self.add(
                        "V10",
                        f"运行 {run_id} 可比性登记 provider {row_provider!r} 与窗口运行口径"
                        f" {window_provider!r} 不符（对抗复验 #4 收紧）",
                    )
                window_stream = self.as_str(window.get("streaming_mode"))
                row_stream = self.as_str(row.get("streaming"))
                if window_stream and row_stream and row_stream != window_stream:
                    self.add(
                        "V10",
                        f"运行 {run_id} 可比性登记 streaming {row_stream!r} 与窗口运行口径"
                        f" {window_stream!r} 不符（对抗复验 #4 收紧）",
                    )

            # 对抗复验 #6 收紧：报告限制与可比性登记交叉核对
            limits = packet.get("report_limits") if isinstance(packet.get("report_limits"), dict) else {}
            for limit_key, row_key in (
                ("data_version", "data_version"),
                ("environment", "environment"),
                ("mock_or_provider", "provider"),
                ("streaming", "streaming"),
            ):
                limit_val = self.as_str(limits.get(limit_key))
                if not limit_val or not by_run:
                    continue
                row_values = [self.as_str(row.get(row_key)) for row in by_run.values()
                              if isinstance(row, dict)]
                if not any(
                    rv and (rv in limit_val or limit_val in rv) for rv in row_values
                ):
                    self.add(
                        "V10",
                        f"report_limits.{limit_key}={limit_val!r} 与可比性登记值"
                        f"（{row_values}）均不符；报告口径须与登记一致（对抗复验 #6 收紧）",
                    )

            # 对抗复验 #4（第二轮）收紧：报告 provider/streaming 还须对上窗口运行口径
            window_providers = {self.as_str(w.get("provider")) for w in windows.values()
                                if self.as_str(w.get("provider"))}
            window_streams = {self.as_str(w.get("streaming_mode")) for w in windows.values()
                              if self.as_str(w.get("streaming_mode"))}
            limit_provider = self.as_str(limits.get("mock_or_provider"))
            limit_stream = self.as_str(limits.get("streaming"))
            if limit_provider and window_providers and limit_provider not in window_providers:
                self.add(
                    "V10",
                    f"report_limits.mock_or_provider={limit_provider!r} 与窗口运行口径"
                    f"（{sorted(window_providers)}）不符（对抗复验 #4 收紧）",
                )
            if limit_stream and window_streams and limit_stream not in window_streams:
                self.add(
                    "V10",
                    f"report_limits.streaming={limit_stream!r} 与窗口运行口径"
                    f"（{sorted(window_streams)}）不符（对抗复验 #4 收紧）",
                )

        if packet.get("handoff_status") == "ready":
            review_ref = self.as_str(packet.get("review_ref"))
            if not review_ref:
                self.add(
                    "V10",
                    "人工审定记录未附上（review_ref 空）却标 ready；"
                    "越权宣称通过/发布不被接受，草稿保持 needs_review",
                )
            else:
                self.check_ref("review_ref", review_ref)
                record = self.load_sidecar("review_ref", review_ref)
                if isinstance(record, dict) and record.get("decision") != "approved_for_delivery":
                    self.add("V10", "审定记录未批准交付（decision!=approved_for_delivery）却标 ready")

    # ---------- 入口 ----------

    def run(self) -> list[str]:
        try:
            packet = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            self.add("ENVELOPE", f"交接包无法读取或解析：{exc}")
            return self.findings
        if not isinstance(packet, dict):
            self.add("ENVELOPE", "交接包必须是 JSON 对象")
            return self.findings

        if packet.get("schema_version") == LEGACY_SCHEMA:
            self.add(
                "SCHEMA",
                f"旧版本 {LEGACY_SCHEMA} 包已拒绝：按 §1.0 跨版本规则以 "
                f"{SCHEMA_VERSION} 新编号重建；旧包保留原文不迁移不覆盖",
            )
            return self.findings

        try:
            self.check_envelope(packet)
            stage = packet.get("stage")
            if stage == "preparation":
                self.check_preparation(packet)
            elif stage == "window":
                self.check_window(packet)
            elif stage == "closeout":
                self.check_closeout(packet)
        except Exception as exc:  # 畸形字段：结构化报错，不抛未处理异常
            self.add(
                "FIELD",
                f"校验中止：字段类型不可预期（{type(exc).__name__}: {exc}）；"
                "请修正字段类型后重跑",
            )
        return self.findings


_sentinel = object()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="pt-handoff 交接包静态校验器（v2）")
    parser.add_argument("packets", nargs="+", help="交接包 JSON 文件路径")
    parser.add_argument("--root", help="引用解析的备用根目录（如案例根）")
    parser.add_argument(
        "--no-ref-check",
        action="store_true",
        help="跳过本地引用可达性检查（仅结构校验）",
    )
    parser.add_argument(
        "--test-mode",
        action="store_true",
        help="测试模式：允许夹具虚拟归档标识与快照侧车；真实包验证禁用",
    )
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root else None
    failed = False
    for raw in args.packets:
        path = Path(raw)
        checker = Checker(path, root, not args.no_ref_check, args.test_mode)
        findings = checker.run()
        if findings:
            failed = True
            print(f"[FAIL] {raw}")
            for finding in findings:
                print(f"  - {finding}")
        else:
            print(f"[PASS] {raw}")
    if failed:
        print("校验未通过：存在上述发现项。", file=sys.stderr)
        return 1
    print("校验通过：全部交接包结构自洽。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
