"""Tests for the pipeline, risk mapping, and calibration tracker."""

from __future__ import annotations

from ai_qc import QualityCheckPipeline, CheckResult, risk_from_results, CalibrationTracker
from ai_qc.risk import RiskLevel
from ai_qc.base import BaseCheck


# ---------------------------------------------------------------------------
# Stub checks for pipeline tests
# ---------------------------------------------------------------------------

class _PassCheck(BaseCheck):
    name = "pass_check"
    risk_level = "L2"

    def check(self, output, context=None):
        return CheckResult(passed=True, confidence=1.0, detail="ok")


class _FailCheck(BaseCheck):
    name = "fail_check"
    risk_level = "L2"

    def check(self, output, context=None):
        return CheckResult(passed=False, confidence=0.5, detail="failed")


class _CriticalFailCheck(BaseCheck):
    name = "critical_fail"
    risk_level = "L4"

    def check(self, output, context=None):
        return CheckResult(passed=False, confidence=0.0, detail="critical fail")


# ---------------------------------------------------------------------------
# Pipeline tests
# ---------------------------------------------------------------------------

class TestPipeline:
    def test_empty_pipeline_returns_l1(self):
        p = QualityCheckPipeline()
        result = p.run("anything")
        assert result.all_passed
        assert result.risk_level == "L1"
        assert result.confidence == 1.0

    def test_all_pass_high_confidence_is_l1(self):
        p = QualityCheckPipeline()
        p.add_check(_PassCheck())
        result = p.run("ok")
        assert result.all_passed
        assert result.risk_level == "L1"

    def test_some_fail_is_l3(self):
        p = QualityCheckPipeline()
        p.add_check(_PassCheck())
        p.add_check(_FailCheck())
        result = p.run("mixed")
        assert not result.all_passed
        assert result.risk_level == "L3"

    def test_critical_fail_is_l4(self):
        p = QualityCheckPipeline()
        p.add_check(_CriticalFailCheck())
        result = p.run("critical")
        assert result.risk_level == "L4"

    def test_check_count(self):
        p = QualityCheckPipeline()
        assert p.check_count == 0
        p.add_check(_PassCheck())
        assert p.check_count == 1
        p.add_check(_FailCheck())
        assert p.check_count == 2

    def test_pipeline_result_structure(self):
        p = QualityCheckPipeline()
        p.add_check(_PassCheck())
        p.add_check(_FailCheck())
        result = p.run("test")
        assert isinstance(result.risk_level, str)
        assert isinstance(result.all_passed, bool)
        assert isinstance(result.confidence, float)
        assert len(result.checks) == 2
        for c in result.checks:
            assert isinstance(c, CheckResult)


# ---------------------------------------------------------------------------
# Risk mapping tests
# ---------------------------------------------------------------------------

class TestRiskMapping:
    def test_empty_list_is_l1(self):
        assert risk_from_results([]) == RiskLevel.L1

    def test_all_pass_high_conf_is_l1(self):
        results = [CheckResult(passed=True, confidence=0.96, detail="")]
        assert risk_from_results(results) == RiskLevel.L1

    def test_all_pass_medium_conf_is_l2(self):
        results = [CheckResult(passed=True, confidence=0.85, detail="")]
        assert risk_from_results(results) == RiskLevel.L2

    def test_some_fail_is_l3(self):
        results = [
            CheckResult(passed=True, confidence=0.9, detail=""),
            CheckResult(passed=False, confidence=0.6, detail="fail"),
        ]
        assert risk_from_results(results) == RiskLevel.L3

    def test_low_confidence_is_l3(self):
        results = [CheckResult(passed=True, confidence=0.5, detail="")]
        assert risk_from_results(results) == RiskLevel.L3

    def test_critical_fail_is_l4(self):
        results = [CheckResult(passed=True, confidence=1.0, detail="")]
        results[0]._check_risk_level = "L4"
        results[0].passed = False
        assert risk_from_results(results) == RiskLevel.L4


# ---------------------------------------------------------------------------
# Calibration tracker tests
# ---------------------------------------------------------------------------

class TestCalibrationTracker:
    def test_empty_report(self):
        t = CalibrationTracker()
        report = t.report()
        assert report["total"] == 0
        assert report["calibration_score"] == 1.0

    def test_perfect_calibration(self):
        t = CalibrationTracker()
        t.record(prediction_passed=True, prediction_confidence=0.9, actual_correct=True)
        t.record(prediction_passed=False, prediction_confidence=0.2, actual_correct=False)
        assert t.count == 2
        score = t.calibration_score()
        # 2 entries: one slightly off in each bin → ECE = 0.15 → score = 0.85
        assert score > 0.8

    def test_poor_calibration(self):
        t = CalibrationTracker()
        t.record(prediction_passed=True, prediction_confidence=0.9, actual_correct=False)
        t.record(prediction_passed=True, prediction_confidence=0.9, actual_correct=False)
        score = t.calibration_score()
        assert score < 0.9  # overconfident

    def test_report_structure(self):
        t = CalibrationTracker()
        t.record(prediction_passed=True, prediction_confidence=1.0, actual_correct=True)
        report = t.report()
        for key in ("total", "correct_predictions", "accuracy", "mean_confidence", "calibration_score"):
            assert key in report
