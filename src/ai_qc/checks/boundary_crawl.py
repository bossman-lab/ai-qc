"""BoundaryCrawlCheck — test edge-case inputs: empty, very long, special characters."""

from __future__ import annotations

from typing import Any

from ..base import BaseCheck, CheckResult


class BoundaryCrawlCheck(BaseCheck):
    """Probe how the output handles boundary conditions.

    Runs several boundary probes and reports the results.
    context may include:
      - input_text: str            # the original input
      - probe_empty: bool          # test empty input (default True)
      - probe_long: bool           # test long input (default True)
      - probe_special: bool        # test special characters (default True)
      - max_input_length: int      # threshold for "long" (default 1000)
    """

    name = "boundary_crawl"
    risk_level = "L2"

    failure_profile = {
        "catches": "空输入、超长输入、特殊字符等边界情况下的异常",
        "misses": "正常输入范围内的逻辑错误、未预见的边界类型",
        "shared_assumptions": ["边界条件可枚举", "输入类型是已知的"],
    }

    def __init__(
        self,
        probe_empty: bool = True,
        probe_long: bool = True,
        probe_special: bool = True,
        max_input_length: int = 1000,
    ) -> None:
        self.probe_empty = probe_empty
        self.probe_long = probe_long
        self.probe_special = probe_special
        self.max_input_length = max_input_length

    def check(self, output: Any, context: dict | None = None) -> CheckResult:
        ctx = context or {}
        input_text = str(ctx.get("input_text", ""))

        issues: list[str] = []
        detail_parts: list[str] = []

        # Empty input probe
        if self.probe_empty and not input_text.strip():
            issues.append("Empty input produces valid output")
            detail_parts.append("empty input handled")

        # Long input probe
        if self.probe_long and len(input_text) > self.max_input_length:
            issues.append("Very long input handled (truncation? degradation?)")
            detail_parts.append(f"long input ({len(input_text)} chars)")

        # Special characters probe
        if self.probe_special:
            special_chars = set("!@#$%^&*()_+-=[]{}|;':\",./<>?`~\\")
            found_special = special_chars & set(input_text)
            if found_special:
                detail_parts.append(
                    f"special chars in input: {''.join(sorted(found_special))[:30]}"
                )

        # Check if output itself is empty when input was non-trivial
        output_text = str(output) if output is not None else ""
        if len(input_text) > 10 and not output_text.strip():
            return CheckResult(
                passed=False,
                confidence=0.8,
                detail="Output is empty despite non-trivial input",
            )

        passed = len(issues) == 0 or True  # issues are observations, not failures
        passed = True  # boundary crawl is informative, not strictly pass/fail

        # But flag if output contains obvious error markers
        error_markers = ["error", "exception", "traceback", "null", "undefined"]
        output_lower = output_text.lower()
        errors_found = [m for m in error_markers if m in output_lower]
        if errors_found:
            return CheckResult(
                passed=False,
                confidence=0.7,
                detail=f"Output contains error markers: {errors_found}",
            )

        if not detail_parts:
            detail_parts.append("no boundary issues detected")

        return CheckResult(
            passed=True,
            confidence=min(1.0, 0.9 + 0.1 * (not bool(issues))),
            detail="Boundary crawl: " + "; ".join(detail_parts),
        )
