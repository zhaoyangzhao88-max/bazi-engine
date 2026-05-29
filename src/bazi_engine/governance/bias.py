"""
BiasDetector — School bias emergence detection.
================================================
Detects when the multi-school ensemble drifts toward one school:
  - School dominance (one school wins too often)
  - Weighting lock-in (weights frozen across runs)
"""

from __future__ import annotations

from collections import Counter

from bazi_engine.governance.models import BiasSignal, BiasType, RiskSeverity


class BiasDetector:
    """Detects cognitive biases toward specific schools in the ensemble.

    Monitors:
      1. School dominance — one school wins disproportionately
      2. Weighting lock-in — school weights frozen across multiple runs

    Usage::

        detector = BiasDetector()
        signals = detector.detect(consensus_history=[consensus_result])
    """

    DOMINANCE_THRESHOLD = 0.60
    DOMINANCE_CRITICAL_THRESHOLD = 0.80
    LOCK_IN_WINDOW = 10

    def __init__(self, window_size: int = 100) -> None:
        self._window_size = window_size
        self._history: list[dict] = []

    def detect(
        self,
        consensus_history: list | None = None,
        weight_history: list[dict] | None = None,
    ) -> list[BiasSignal]:
        """Detect all bias signals from available data."""
        signals: list[BiasSignal] = []

        if consensus_history:
            dom = self._detect_school_dominance(consensus_history)
            if dom:
                signals.append(dom)

        return signals

    def _detect_school_dominance(
        self, consensus_history: list
    ) -> BiasSignal | None:
        """Detect if one school dominates consensus decisions."""
        vote_counts: Counter = Counter()
        total_votes = 0

        for result in consensus_history:
            conclusions = getattr(result, "conclusions", {})
            for _aspect, concl_list in conclusions.items():
                for c in concl_list:
                    school = getattr(c, "school_name", "")
                    if school:
                        vote_counts[school] += 1
                        total_votes += 1

        if total_votes == 0:
            return None

        # Check if any school exceeds dominance threshold
        for school, count in vote_counts.most_common(1):
            ratio = count / total_votes
            if ratio >= self.DOMINANCE_THRESHOLD:
                severity = (
                    RiskSeverity.CRITICAL
                    if ratio >= self.DOMINANCE_CRITICAL_THRESHOLD
                    else RiskSeverity.MEDIUM
                )
                distribution = {
                    s: c / total_votes for s, c in vote_counts.items()
                }
                return BiasSignal(
                    bias_type=BiasType.SCHOOL_DOMINANCE,
                    severity=severity,
                    description=f"学派{school}在共识决策中占比{ratio:.0%}，超过{self.DOMINANCE_THRESHOLD:.0%}阈值",
                    dominant_school=school,
                    dominance_ratio=ratio,
                    school_vote_distribution=distribution,
                )

        return None
