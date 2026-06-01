"""L1–L4 risk level definitions and mapping logic."""

from __future__ import annotations

from enum import Enum
from typing import Sequence

from .base import CheckResult


class RiskLevel(str, Enum):
    """Risk tiers for quality assessment."""

    L1 = "L1"  # All passed + confidence > 0.95  → auto-pass
    L2 = "L2"  # All passed + confidence 0.8–0.95 → property check pass
    L3 = "L3"  # Some failed / confidence < 0.8  → recommend sampling
    L4 = "L4"  # Critical check failed            → mandatory human review

    @classmethod
    def highest(cls) -> "RiskLevel":
        return cls.L4

    def __ge__(self, other: str | "RiskLevel") -> bool:
        order = ["L1", "L2", "L3", "L4"]
        if isinstance(other, str):
            other = RiskLevel(other)
        return order.index(self.value) >= order.index(other.value)


def risk_from_results(results: Sequence[CheckResult]) -> RiskLevel:
    """Map a list of CheckResults to a risk level using L1–L4 rules."""
    if not results:
        return RiskLevel.L1

    avg_conf = sum(r.confidence for r in results) / len(results)

    # L4: any critical (L4-level) check failed
    for r in results:
        if getattr(r, "_check_risk_level", None) == "L4" and not r.passed:
            return RiskLevel.L4

    # L3: any failure or low confidence
    any_failed = any(not r.passed for r in results)
    if any_failed or avg_conf < 0.8:
        return RiskLevel.L3

    # L1 vs L2
    if avg_conf > 0.95:
        return RiskLevel.L1
    return RiskLevel.L2
