"""QualityCheckPipeline — orchestrator that runs checks and maps results to risk levels."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Sequence

from .base import BaseCheck, CheckResult
from .risk import RiskLevel, risk_from_results


@dataclass
class PipelineResult:
    """Aggregated result from running the pipeline."""

    risk_level: str  # 'L1' | 'L2' | 'L3' | 'L4'
    checks: list[CheckResult]
    all_passed: bool
    confidence: float


class QualityCheckPipeline:
    """Orchestrator for running multiple quality checks against an output."""

    def __init__(self) -> None:
        self._checks: list[BaseCheck] = []

    def add_check(self, check: BaseCheck) -> "QualityCheckPipeline":
        """Register a check (returns self for chaining)."""
        self._checks.append(check)
        return self

    @property
    def check_count(self) -> int:
        return len(self._checks)

    def run(self, output: Any, context: dict | None = None) -> PipelineResult:
        """Run all registered checks against *output*."""
        results: list[CheckResult] = []
        for check in self._checks:
            r = check.check(output, context=context)
            r._check_risk_level = getattr(check, "risk_level", "L2")  # for risk mapping
            results.append(r)

        risk = risk_from_results(results)
        all_passed = all(r.passed for r in results)
        avg_conf = sum(r.confidence for r in results) / len(results) if results else 1.0

        return PipelineResult(
            risk_level=risk.value,
            checks=results,
            all_passed=all_passed,
            confidence=avg_conf,
        )
