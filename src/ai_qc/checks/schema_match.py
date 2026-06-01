"""SchemaMatchCheck — verify output contains required fields with correct types."""

from __future__ import annotations

from typing import Any

from ..base import BaseCheck, CheckResult


class SchemaMatchCheck(BaseCheck):
    """Check that the output is a dict (or object) with expected keys and optional type constraints.

    context may include:
      - expected_fields: list[str]
      - optional_fields: list[str]
      - field_types: dict[str, type]   # e.g. {"age": int, "name": str}
    """

    name = "schema_match"
    risk_level = "L2"

    failure_profile = {
        "catches": "字段缺失、类型不匹配、结构格式错误",
        "misses": "语义错误、业务逻辑错误、数据分布偏差",
        "shared_assumptions": ["输入格式是预定义的", "字段名是确定的"],
    }

    def __init__(
        self,
        expected_fields: list[str] | None = None,
        optional_fields: list[str] | None = None,
        field_types: dict[str, type] | None = None,
    ) -> None:
        self.expected_fields = expected_fields or []
        self.optional_fields = optional_fields or []
        self.field_types = field_types or {}

    def check(self, output: Any, context: dict | None = None) -> CheckResult:
        ctx = context or {}
        expected = ctx.get("expected_fields", self.expected_fields)
        optional = ctx.get("optional_fields", self.optional_fields)
        field_types = ctx.get("field_types", self.field_types)

        if not isinstance(output, dict):
            return CheckResult(
                passed=False,
                confidence=1.0,
                detail=f"Expected dict, got {type(output).__name__}",
            )

        missing = [f for f in expected if f not in output]
        if missing:
            return CheckResult(
                passed=False,
                confidence=1.0,
                detail=f"Missing required fields: {missing}",
            )

        type_errors: list[str] = []
        for field, expected_type in field_types.items():
            if field in output and not isinstance(output[field], expected_type):
                type_errors.append(
                    f"'{field}': expected {expected_type.__name__}, "
                    f"got {type(output[field]).__name__}"
                )

        if type_errors:
            return CheckResult(
                passed=False,
                confidence=1.0,
                detail="Type mismatches: " + "; ".join(type_errors),
            )

        present = len(expected) + sum(1 for f in optional if f in output)
        total = len(expected) + len(optional)
        if total > 0:
            coverage = present / total
        else:
            coverage = 1.0

        return CheckResult(
            passed=True,
            confidence=min(1.0, coverage + 0.3),  # bonus for meeting expectations
            detail=f"All {len(expected)} required fields present",
        )
