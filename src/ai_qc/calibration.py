"""CalibrationTracker — record prediction vs. reality and compute calibration scores."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CalibrationEntry:
    prediction_passed: bool
    prediction_confidence: float
    actual_correct: bool  # ground truth after deployment
    check_name: str = ""
    metadata: dict | None = None


class CalibrationTracker:
    """Track calibration between checker predictions and real-world outcomes."""

    def __init__(self) -> None:
        self._entries: list[CalibrationEntry] = []

    def record(
        self,
        prediction_passed: bool,
        prediction_confidence: float,
        actual_correct: bool,
        check_name: str = "",
        metadata: dict | None = None,
    ) -> None:
        self._entries.append(
            CalibrationEntry(
                prediction_passed=prediction_passed,
                prediction_confidence=prediction_confidence,
                actual_correct=actual_correct,
                check_name=check_name,
                metadata=metadata,
            )
        )

    @property
    def count(self) -> int:
        return len(self._entries)

    def calibration_score(self) -> float:
        """Compute calibration score: how well predicted confidence matches actual accuracy.

        Uses Expected Calibration Error (ECE)-inspired metric.
        Returns 1.0 for perfect calibration, 0.0 for worst.
        """
        if not self._entries:
            return 1.0

        # Group predictions into confidence bins (4 bins: 0-0.25, 0.25-0.5, 0.5-0.75, 0.75-1.0)
        bins: dict[str, dict[str, float | int]] = {
            "0-25": {"count": 0, "acc_sum": 0.0, "conf_sum": 0.0},
            "25-50": {"count": 0, "acc_sum": 0.0, "conf_sum": 0.0},
            "50-75": {"count": 0, "acc_sum": 0.0, "conf_sum": 0.0},
            "75-100": {"count": 0, "acc_sum": 0.0, "conf_sum": 0.0},
        }

        for e in self._entries:
            conf = e.prediction_confidence
            if conf < 0.25:
                key = "0-25"
            elif conf < 0.50:
                key = "25-50"
            elif conf < 0.75:
                key = "50-75"
            else:
                key = "75-100"

            bins[key]["count"] += 1  # type: ignore[operator]
            bins[key]["acc_sum"] += float(e.actual_correct)  # type: ignore[operator]
            bins[key]["conf_sum"] += conf  # type: ignore[operator]

        total = len(self._entries)
        ece = 0.0
        for key in bins:
            n = bins[key]["count"]  # type: ignore[operator]
            if n == 0:
                continue
            acc = bins[key]["acc_sum"] / n  # type: ignore[operator]
            avg_conf = bins[key]["conf_sum"] / n  # type: ignore[operator]
            ece += (n / total) * abs(acc - avg_conf)

        return max(0.0, 1.0 - ece)

    def report(self) -> dict[str, Any]:
        """Return a summary calibration report."""
        if not self._entries:
            return {"total": 0, "calibration_score": 1.0, "message": "No entries recorded."}

        correct = sum(1 for e in self._entries if e.actual_correct)
        predicted_pass = sum(1 for e in self._entries if e.prediction_passed)
        accuracy = correct / len(self._entries)
        precision = (
            predicted_pass / len(self._entries) if self._entries else 0.0
        )  # renamed to avoid confusion

        return {
            "total": len(self._entries),
            "correct_predictions": correct,
            "predicted_passed": predicted_pass,
            "accuracy": round(accuracy, 4),
            "mean_confidence": round(
                sum(e.prediction_confidence for e in self._entries) / len(self._entries), 4
            ),
            "calibration_score": round(self.calibration_score(), 4),
        }
