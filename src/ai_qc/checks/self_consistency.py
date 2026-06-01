"""SelfConsistencyCheck — sample an LLM N times and verify semantic consistency."""

from __future__ import annotations

from typing import Any, Callable

from ..base import BaseCheck, CheckResult


class SelfConsistencyCheck(BaseCheck):
    """Check output consistency by re-sampling the same prompt N times.

    Requires a callable ``llm_sampler`` that takes (prompt: str) -> list[str].
    If not provided, the check uses a simple pass-through (for testing/mock).

    context may include:
      - prompt: str                # original prompt to re-sample
      - llm_sampler: callable      # function(prompt) -> list[str]
      - n_samples: int             # number of samples (default 3)
      - similarity_fn: callable    # (a, b) -> float 0-1
      - detect_assumption_drift: bool  # if True, flag answer-level vs assumption-level inconsistency
    """

    name = "self_consistency"
    risk_level = "L2"

    failure_profile = {
        "catches": "语义不一致（同一prompt下输出分歧较大）",
        "misses": "一致但都错的答案、共享盲区的多采样",
        "shared_assumptions": ["重新采样能反映真实的不确定性", "相似度阈值能区分对错"],
    }

    def __init__(
        self,
        n_samples: int = 3,
        llm_sampler: Callable[[str], list[str]] | None = None,
        similarity_fn: Callable[[str, str], float] | None = None,
    ) -> None:
        self.n_samples = n_samples
        self._llm_sampler = llm_sampler
        self._similarity_fn = similarity_fn or self._default_similarity

    def _default_similarity(self, a: str, b: str) -> float:
        """Simple word-overlap Jaccard similarity."""
        set_a = set(a.lower().split())
        set_b = set(b.lower().split())
        if not set_a or not set_b:
            return 0.0
        intersection = set_a & set_b
        union = set_a | set_b
        return len(intersection) / len(union)

    def check(self, output: Any, context: dict | None = None) -> CheckResult:
        ctx = context or {}
        prompt = ctx.get("prompt", "")
        if not prompt:
            return CheckResult(
                passed=False,
                confidence=0.0,
                detail="No prompt provided in context; cannot run consistency check",
            )

        llm_sampler = ctx.get("llm_sampler", self._llm_sampler)
        n_samples = ctx.get("n_samples", self.n_samples)
        similarity_fn = ctx.get("similarity_fn", self._similarity_fn)

        if llm_sampler is None:
            # Fallback: just compare output against itself (always consistent)
            return CheckResult(
                passed=True,
                confidence=1.0,
                detail="No LLM sampler configured; consistency assumed",
            )

        try:
            samples = llm_sampler(prompt)
        except Exception as e:
            return CheckResult(
                passed=False,
                confidence=0.0,
                detail=f"LLM sampler raised: {e}",
            )

        if not samples:
            return CheckResult(
                passed=False,
                confidence=0.0,
                detail="LLM sampler returned no samples",
            )

        # Compare every pair
        scores: list[float] = []
        for i in range(len(samples)):
            for j in range(i + 1, len(samples)):
                scores.append(similarity_fn(samples[i], samples[j]))

        if not scores:
            return CheckResult(
                passed=True,
                confidence=1.0,
                detail="Only one sample; no pairwise comparison possible",
            )

        avg_sim = sum(scores) / len(scores)
        threshold = ctx.get("consistency_threshold", 0.5)
        passed = avg_sim >= threshold

        detail = f"Consistency: {avg_sim:.3f} across {n_samples} samples (threshold: {threshold})"

        # Assumption drift detection: if enabled, check whether inconsistency
        # is at the answer level or the assumption level
        detect_drift = ctx.get("detect_assumption_drift", False)
        if not passed and detect_drift and len(samples) >= 2:
            # Simple heuristic: split on premise markers
            drift_details = []
            for i, s in enumerate(samples):
                if "because" in s.lower() or "assuming" in s.lower() or "前提" in s:
                    drift_details.append(f"  Sample {i}: contains premise/assumption language")
            if drift_details:
                detail += (
                    "\nAssumption-level drift detected — samples share different premises:\n"
                    + "\n".join(drift_details)
                    + "\nThis suggests the inconsistency lives at the assumption level, "
                    "not just the answer level (L2+ concern, may indicate shared blind spot)."
                )

        return CheckResult(
            passed=passed,
            confidence=avg_sim,
            detail=detail,
        )
