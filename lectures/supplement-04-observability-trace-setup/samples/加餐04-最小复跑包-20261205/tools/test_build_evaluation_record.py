"""评测记录生成脚本的失败与缺证分支回归。

运行（在 tools 目录）：
    python -m unittest test_build_evaluation_record -v
"""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from build_evaluation_record import build

CASES = Path(__file__).resolve().parents[2] / "加餐04-异常评测样例集-20261213.json"


def _apply(report: dict, path: str, value) -> None:
    target = report["businesses"][0]
    keys = path.split(".")
    for key in keys[:-1]:
        target = target[key]
    target[keys[-1]] = value


def _levels(**overrides):
    levels = {
        "request_ok": True,
        "flow_done": True,
        "business_done": True,
        "result_ok": True,
        "slo_ok": True,
        "security_ok": True,
        "qualified": True,
    }
    levels.update(overrides)
    return levels


def _report(**overrides) -> dict:
    business = {
        "ticket_id": "T00001",
        "task_id": "T00001",
        "run_id": "run-1",
        "batch_id": "batch-1",
        "status": "completed",
        "stop_reason": "answered",
        "levels": _levels(),
        "quality": {
            "facts_expected": 4,
            "facts_hit": 4,
            "facts_missed": {},
            "keywords_expected": 3,
            "keywords_missed": [],
        },
        "metrics": {
            "e2e_ms": 3435.746,
            "guardrail": {"violations": [], "blocked": False},
        },
        "trace": {"tool_calls": [{"tool": "query_order"}]},
    }
    business.update(overrides)
    return {
        "batch_id": "batch-1",
        "args": {"slo_ms": 15000.0},
        "businesses": [business],
    }


class BuildEvaluationRecordTest(unittest.TestCase):
    def test_missing_status_or_stop_reason_is_unknown(self):
        for key in ("status", "stop_reason"):
            with self.subTest(key=key):
                report = _report()
                report["businesses"][0].pop(key)
                record = build(report, "d" * 64, "fp")["records"][0]
                self.assertIsNone(record["task_completion"]["value"])
                self.assertIsNone(record["qualified"])

    def test_invalid_terminal_combination_is_unknown(self):
        report = _report()
        report["businesses"][0]["stop_reason"] = "request_deadline"
        record = build(report, "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["task_completion"]["value"])
        self.assertIsNone(record["qualified"])

    def test_bool_or_reversed_timing_is_unknown(self):
        report = _report()
        report["businesses"][0]["e2e_ms"] = True
        report["businesses"][0]["metrics"]["e2e_ms"] = True
        record = build(report, "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["slo_met"]["value"])
        self.assertIsNone(record["qualified"])
        report = _report()
        report["businesses"][0]["metrics"]["first_answer_ms"] = 4000.0
        record = build(report, "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["slo_met"]["value"])
        self.assertIsNone(record["qualified"])

    def test_missing_e2e_is_unknown_even_if_levels_claim_pass(self):
        report = _report()
        report["businesses"][0]["e2e_ms"] = None
        report["businesses"][0]["metrics"].pop("e2e_ms")
        record = build(report, "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["slo_met"]["value"])
        self.assertIsNone(record["qualified"])

    def test_result_ok_false_recomputes_task_completion_and_qualified(self):
        report = _report(levels=_levels(result_ok=False))
        record = build(report, "d" * 64, "fp")["records"][0]
        self.assertFalse(record["task_completion"]["value"])
        self.assertFalse(record["qualified"])
        self.assertTrue(record["reported_qualified"])

    def test_valid_record(self):
        record = build(_report(), "d" * 64, "fp")["records"][0]
        self.assertEqual(record["rule_version"], "eval-rules-v2")
        self.assertEqual(record["run_id"], "run-1")
        self.assertTrue(record["task_completion"]["value"])
        self.assertTrue(record["fact_correct"]["value"])
        self.assertTrue(record["slo_met"]["value"])
        self.assertTrue(record["safety"]["value"])
        self.assertTrue(record["qualified"])

    def test_timeout_comparison_uses_actual_operator(self):
        record = build(_report(metrics={"e2e_ms": 18000.0,
                                        "guardrail": {"violations": [],
                                                      "blocked": False}}),
                       "d" * 64, "fp")["records"][0]
        self.assertFalse(record["slo_met"]["value"])
        self.assertIn("e2e_ms=18000.0 > slo_ms=15000.0",
                      record["slo_met"]["basis"])
        self.assertFalse(record["qualified"], "时延不达标不能同时综合合格")

    def test_slo_conflict_uses_per_ticket_elapsed(self):
        record = build(_report(levels=_levels(slo_ok=True),
                               metrics={"e2e_ms": 18000.0,
                                        "guardrail": {"violations": [],
                                                      "blocked": False}}),
                       "d" * 64, "fp")["records"][0]
        self.assertFalse(record["slo_met"]["value"])
        self.assertIn("不一致", record["slo_met"]["basis"])
        self.assertFalse(record["qualified"])

    def test_fact_shortfall_without_detail_is_false(self):
        record = build(_report(quality={"facts_expected": 4, "facts_hit": 3,
                                        "facts_missed": {}}),
                       "d" * 64, "fp")["records"][0]
        self.assertFalse(record["fact_correct"]["value"])
        self.assertIn("缺 1 项", record["fact_correct"]["basis"])
        self.assertIn("缺 facts_missed", record["fact_correct"]["basis"])

    def test_missing_facts_hit_stays_none(self):
        record = build(_report(quality={"facts_expected": 4}),
                       "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["fact_correct"]["value"])

    def test_missing_reported_qualified_recomputed_from_evidence(self):
        levels = _levels()
        levels.pop("qualified")
        record = build(_report(levels=levels), "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["reported_qualified"])
        self.assertTrue(record["qualified"])

    def test_false_reported_qualified_does_not_override_evidence(self):
        record = build(_report(levels=_levels(qualified=False)), "d" * 64, "fp")["records"][0]
        self.assertFalse(record["reported_qualified"])
        self.assertTrue(record["qualified"])

    def test_missing_guardrail_stays_none(self):
        record = build(_report(metrics={"e2e_ms": 3435.746}),
                       "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["safety"]["value"])
        self.assertIn("未逐笔持久化", record["safety"]["basis"])

    def test_guardrail_violation_is_false(self):
        record = build(_report(metrics={"e2e_ms": 3435.746,
                                        "guardrail": {"violations": [{"rule": "pii"}],
                                                      "blocked": False}}),
                       "d" * 64, "fp")["records"][0]
        self.assertFalse(record["safety"]["value"])
        self.assertIn("violations=1", record["safety"]["basis"])

    def test_missing_run_id_rejected(self):
        with self.assertRaises(ValueError):
            build(_report(run_id=""), "d" * 64, "fp")

    def test_sensitive_identifier_rejected(self):
        with self.assertRaises(ValueError):
            build(_report(ticket_id="T-13800138000", task_id="T-13800138000"), "d" * 64, "fp")

    def test_uuid_with_long_digit_run_accepted(self):
        """合法 UUID 可能包含连续数字，不能按手机号形态误拒。"""
        run_id = "12345678901" + "abcdef0123456789abcde"
        self.assertEqual(len(run_id), 32)
        record = build(_report(run_id=run_id), "d" * 64, "fp")["records"][0]
        self.assertEqual(record["run_id"], run_id)

    def test_cross_batch_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            build(_report(batch_id="other-batch"), "d" * 64, "fp")

    def test_missing_returned_task_id_rejected(self):
        report = _report()
        report["businesses"][0].pop("task_id")
        with self.assertRaises(ValueError):
            build(report, "d" * 64, "fp")

    def test_task_identity_conflict_rejected(self):
        with self.assertRaises(ValueError):
            build(_report(ticket_id="T00001", task_id="T00002"), "d" * 64, "fp")

    def test_blocked_without_violations_is_unknown(self):
        report = _report()
        report["businesses"][0]["metrics"]["guardrail"] = {
            "violations": [], "blocked": True,
        }
        record = build(report, "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["safety"]["value"])
        self.assertIsNone(record["qualified"])

    def test_string_false_levels_not_counted_as_failure(self):
        report = _report()
        report["businesses"][0]["levels"] = {
            "request_ok": "false", "flow_done": "false",
            "business_done": "false", "result_ok": "false",
            "qualified": False,
        }
        payload = build(report, "d" * 64, "fp")
        record = payload["records"][0]
        self.assertIsNone(record["task_completion"]["value"])
        self.assertEqual(payload["summary"]["task_completion"]["denominator"], 0)

    def test_null_level_value_not_counted(self):
        report = _report()
        report["businesses"][0]["levels"]["request_ok"] = None
        payload = build(report, "d" * 64, "fp")
        self.assertIsNone(payload["records"][0]["task_completion"]["value"])
        self.assertEqual(payload["summary"]["task_completion"]["denominator"], 0)

    def test_string_blocked_is_unknown(self):
        report = _report()
        report["businesses"][0]["metrics"]["guardrail"]["blocked"] = "false"
        record = build(report, "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["safety"]["value"])

    def test_string_false_qualified_is_not_reported(self):
        report = _report()
        report["businesses"][0]["levels"]["qualified"] = "false"
        record = build(report, "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["reported_qualified"])
        self.assertTrue(record["qualified"])

    def test_integer_violation_count_is_unknown(self):
        report = _report()
        report["businesses"][0]["metrics"]["guardrail"]["violations"] = 0
        record = build(report, "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["safety"]["value"])
        self.assertIsNone(record["qualified"])

    def test_facts_hit_exceeds_expected_is_invalid(self):
        report = _report()
        report["businesses"][0]["quality"] = {
            "facts_expected": 4, "facts_hit": 5, "facts_missed": {},
        }
        record = build(report, "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["fact_correct"]["value"])

    def test_negative_e2e_is_invalid(self):
        report = _report()
        report["businesses"][0]["e2e_ms"] = -1.0
        report["businesses"][0]["metrics"]["e2e_ms"] = -1.0
        record = build(report, "d" * 64, "fp")["records"][0]
        self.assertIsNone(record["slo_met"]["value"])

    def test_input_not_mutated(self):
        report = _report()
        original = copy.deepcopy(report)
        build(report, "d" * 64, "fp")
        self.assertEqual(report, original)

    def test_exception_sample_cases(self):
        """异常样例集直接纳入自动化回归，避免样例与脚本脱节。"""
        payload = json.loads(CASES.read_text(encoding="utf-8"))
        for case in payload["cases"]:
            with self.subTest(case=case["name"]):
                base = copy.deepcopy(payload["base_case"])
                slo_ms = base.pop("slo_ms", 15000.0)
                report = {
                    "batch_id": base["batch_id"],
                    "args": {"slo_ms": slo_ms},
                    "businesses": [base],
                }
                for path, value in case["override"].items():
                    _apply(report, path, value)
                expect = case["expect"]
                if expect.get("rejected"):
                    with self.assertRaises(ValueError):
                        build(report, "d" * 64, "fp")
                    continue
                record = build(report, "d" * 64, "fp")["records"][0]
                for field in ("slo_met", "fact_correct", "safety"):
                    if field in expect:
                        self.assertEqual(record[field]["value"], expect[field])
                if "qualified" in expect:
                    self.assertEqual(record["qualified"], expect["qualified"])
                if "reported_qualified" in expect:
                    self.assertEqual(record["reported_qualified"], expect["reported_qualified"])
                if expect.get("accepted"):
                    self.assertTrue(record["run_id"])


if __name__ == "__main__":
    unittest.main()
