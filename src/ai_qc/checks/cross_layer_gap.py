"""CrossLayerGapCheck — detect shared blind-spot assumptions across layers."""

from __future__ import annotations

from typing import Any

from ..base import BaseCheck, CheckResult


class CrossLayerGapCheck(BaseCheck):
    """Detect whether active checks across layers share blind-spot assumptions.

    Checks declare their assumptions via ``failure_profile["shared_assumptions"]``.
    This check scans all active checks, groups them by shared assumptions, and
    flags any assumption that appears in two or more *different* risk levels.

    context may include:
      - active_checks: list[BaseCheck]   # all currently registered checks
    """

    name = "cross_layer_gap"
    risk_level = "L3"

    failure_profile = {
        "catches": "共享盲区假设（不同层依赖同一未验证的前提）",
        "misses": "单层内有缺陷但不同层不共享假设的失效",
        "shared_assumptions": ["验证体系各层应当正交"],
    }

    def check(self, output: Any, context: dict | None = None) -> CheckResult:
        ctx = context or {}
        checks: list[BaseCheck] = ctx.get("active_checks", [])
        if not checks:
            return CheckResult(
                passed=True,
                confidence=1.0,
                detail="No active checks to analyze; no gap detected",
            )

        # Build assumption → list of (check_name, risk_level)
        assumption_map: dict[str, list[tuple[str, str]]] = {}
        for chk in checks:
            for assumption in chk.get_assumptions():
                assumption_map.setdefault(assumption, []).append(
                    (chk.name, chk.risk_level)
                )

        # Find assumptions shared across different risk levels
        shared: list[dict[str, Any]] = []
        for assumption, sources in assumption_map.items():
            levels = {s[1] for s in sources}
            if len(levels) >= 2:
                shared.append({
                    "assumption": assumption,
                    "shared_by": [{"check": s[0], "level": s[1]} for s in sources],
                    "levels": sorted(levels),
                })

        if not shared:
            return CheckResult(
                passed=True,
                confidence=0.95,
                detail="No shared assumptions detected across different risk levels",
            )

        detail_lines = [f"Detected {len(shared)} shared assumption(s) across layers:"]
        for item in shared:
            detail_lines.append(
                f'  - "{item["assumption"]}" shared by '
                f'{", ".join(s["check"] for s in item["shared_by"])} '
                f"(levels: {', '.join(item['levels'])})"
            )

        return CheckResult(
            passed=False,
            confidence=0.7,
            detail="\n".join(detail_lines),
        )
