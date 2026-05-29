"""
ReinforcementGuard — Recursive activation detection.
=====================================================
Prevents rules from forming self-reinforcing feedback loops where
a rule's activation increases its own future activation probability.
"""

from __future__ import annotations

from collections import Counter

from bazi_engine.governance.models import ReinforcementSignal, RiskSeverity


class ReinforcementGuard:
    """Detects recursive rule activation and feedback loops.

    Usage::

        guard = ReinforcementGuard()
        guard.record_activation_chain(["rule_001", "rule_023", "rule_001"])
        signals = guard.detect()
    """

    MAX_CHAIN_DEPTH = 5
    RECURSIVE_FREQUENCY_THRESHOLD = 0.3
    ESCALATION_RATIO = 1.5

    def __init__(self, window_size: int = 100) -> None:
        self._window_size = window_size
        self._activation_chains: list[tuple[str, ...]] = []
        self._rule_activation_counts: Counter = Counter()
        self._total_activations: int = 0

    def record_activation_chain(self, chain: list[str]) -> None:
        """Record one activation chain from a single evaluation."""
        chain_tuple = tuple(chain)
        self._activation_chains.append(chain_tuple)
        self._total_activations += len(chain)

        for rule_id in set(chain):
            self._rule_activation_counts[rule_id] += 1

        # Trim history
        if len(self._activation_chains) > self._window_size:
            removed = self._activation_chains.pop(0)
            self._total_activations -= len(removed)

    def detect(self) -> list[ReinforcementSignal]:
        """Detect all reinforcement signals from recorded history."""
        signals: list[ReinforcementSignal] = []

        # 1. Recursive chain detection
        recursive = self._detect_recursive_chains()
        if recursive:
            signals.append(recursive)

        # 2. High-frequency single rules
        freq = self._detect_high_frequency()
        signals.extend(freq)

        return signals

    def _detect_recursive_chains(self) -> ReinforcementSignal | None:
        """Detect chains where a rule activates itself (A→...→A)."""
        for chain in self._activation_chains:
            seen: set[str] = set()
            for rule_id in chain:
                if rule_id in seen:
                    # Cycle detected
                    return ReinforcementSignal(
                        pattern_id=f"recursive-{rule_id}",
                        description=f"规则{rule_id}在激活链中形成循环: {'→'.join(chain)}",
                        activation_chain=chain,
                        chain_depth=len(chain),
                        cycle_detected=True,
                        severity=RiskSeverity.HIGH,
                    )
                seen.add(rule_id)

        # Check for deep chains (suspicious even without direct cycle)
        for chain in self._activation_chains:
            if len(chain) > self.MAX_CHAIN_DEPTH:
                return ReinforcementSignal(
                    pattern_id="deep-chain",
                    description=f"激活链深度过大({len(chain)}层)，可能存在隐性循环",
                    activation_chain=chain,
                    chain_depth=len(chain),
                    cycle_detected=False,
                    severity=RiskSeverity.MEDIUM,
                )

        return None

    def _detect_high_frequency(self) -> list[ReinforcementSignal]:
        """Detect rules that activate disproportionately often."""
        signals: list[ReinforcementSignal] = []

        if self._total_activations == 0:
            return signals

        num_chains = max(1, len(self._activation_chains))

        for rule_id, count in self._rule_activation_counts.most_common(3):
            frequency = count / num_chains
            if frequency > self.RECURSIVE_FREQUENCY_THRESHOLD:
                signals.append(
                    ReinforcementSignal(
                        pattern_id=f"high-freq-{rule_id}",
                        description=f"规则{rule_id}激活频率过高({frequency:.0%})，可能形成正反馈",
                        activation_count=count,
                        frequency_score=min(1.0, frequency),
                        severity=(
                            RiskSeverity.HIGH
                            if frequency > 0.6
                            else RiskSeverity.MEDIUM
                        ),
                    )
                )

        return signals
