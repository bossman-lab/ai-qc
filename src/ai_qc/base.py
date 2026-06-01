"""BaseCheck abstract base and CheckResult dataclass."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class CheckResult:
    """Result of a single quality check."""

    passed: bool
    confidence: float  # 0.0 – 1.0
    detail: str
    metadata: dict | None = field(default=None)

    def __post_init__(self) -> None:
        self.confidence = max(0.0, min(1.0, self.confidence))


class BaseCheck(ABC):
    """Abstract base for all quality checks."""

    name: str = ""
    risk_level: str = "L2"  # L1 | L2 | L3 | L4
    failure_profile: dict | None = None
    """Declare what this check catches, misses, and shared assumptions.

    Example:
        {
            "catches": "格式错误、字段缺失",
            "misses": "语义错误、业务逻辑",
            "shared_assumptions": ["输入格式是预定义的"]
        }
    """

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if not cls.name:
            cls.name = cls.__name__

    def get_assumptions(self) -> list[str]:
        """Return shared assumptions declared in failure_profile, or empty."""
        if self.failure_profile:
            return self.failure_profile.get("shared_assumptions", [])
        return []

    @abstractmethod
    def check(self, output: Any, context: dict | None = None) -> CheckResult:
        """Examine `output` and return a CheckResult."""
        ...
