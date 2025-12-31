"""
Decision memory model for the learning system.

Implements the decision matrix (M) from the thesis that stores
decision history and enables learning from past choices.

Based on the thesis by Salah Ben Hédi Bousbia (2006), Chapter III.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class DecisionRecord:
    """
    A single decision record in the memory.

    Stores all information about a decision made by an entity,
    including context, choice made, and resulting performance.

    Attributes:
        timestamp: When the decision was made
        decision_cycle: Which decision cycle this belongs to
        strategy_used: Code of the strategy that was selected
        context_state: Snapshot of system state when deciding
        decision_made: The actual choice (machine_id or task_id)
        performance_result: Measured performance after the decision
        weight_at_decision: Strategy weights when decision was made
    """

    timestamp: float
    decision_cycle: int
    strategy_used: str
    context_state: dict[str, Any]
    decision_made: Any
    performance_result: Optional[float] = None
    weight_at_decision: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "timestamp": self.timestamp,
            "decision_cycle": self.decision_cycle,
            "strategy_used": self.strategy_used,
            "context_state": self.context_state,
            "decision_made": self.decision_made,
            "performance_result": self.performance_result,
            "weight_at_decision": self.weight_at_decision,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DecisionRecord":
        """Create from dictionary."""
        return cls(
            timestamp=data["timestamp"],
            decision_cycle=data["decision_cycle"],
            strategy_used=data["strategy_used"],
            context_state=data["context_state"],
            decision_made=data["decision_made"],
            performance_result=data.get("performance_result"),
            weight_at_decision=data.get("weight_at_decision", {}),
        )


class DecisionMemory:
    """
    Memory system for storing and analyzing decision history.

    Implements the decision matrix M[d][s] from the thesis where:
    - d = decision cycle index
    - s = strategy used

    The memory supports:
    - Adding new decisions
    - Applying forgetting factor to old decisions
    - Computing strategy performance statistics
    - Retrieving similar past decisions for context-based learning

    Attributes:
        max_history: Maximum number of decisions to store
        records: List of all decision records
        strategy_performance: Aggregated performance per strategy
    """

    def __init__(self, max_history: int = 100):
        """
        Initialize decision memory.

        Args:
            max_history: Maximum records to keep (oldest are removed)
        """
        self.max_history = max_history
        self.records: list[DecisionRecord] = []
        self._decision_cycle = 0

        # Cached performance statistics
        self._strategy_total_performance: dict[str, float] = defaultdict(float)
        self._strategy_decision_count: dict[str, int] = defaultdict(int)
        self._cache_valid = False

    @property
    def current_decision_cycle(self) -> int:
        """Current decision cycle number."""
        return self._decision_cycle

    def add_record(
        self,
        strategy_used: str,
        context_state: dict[str, Any],
        decision_made: Any,
        timestamp: float,
        current_weights: Optional[dict[str, float]] = None,
    ) -> DecisionRecord:
        """
        Add a new decision record to memory.

        Args:
            strategy_used: Code of strategy that was selected
            context_state: System state at decision time
            decision_made: The choice made (machine_id, task_id, etc.)
            timestamp: Current simulation time
            current_weights: Snapshot of strategy weights

        Returns:
            The created DecisionRecord
        """
        self._decision_cycle += 1

        record = DecisionRecord(
            timestamp=timestamp,
            decision_cycle=self._decision_cycle,
            strategy_used=strategy_used,
            context_state=context_state,
            decision_made=decision_made,
            weight_at_decision=current_weights.copy() if current_weights else {},
        )

        self.records.append(record)
        self._cache_valid = False

        # Trim old records if needed
        if len(self.records) > self.max_history:
            removed = self.records.pop(0)
            # Update cached stats by removing old record's contribution
            if removed.performance_result is not None:
                self._strategy_total_performance[
                    removed.strategy_used
                ] -= removed.performance_result
                self._strategy_decision_count[removed.strategy_used] -= 1

        return record

    def update_last_performance(self, performance: float) -> None:
        """
        Update the performance result of the most recent decision.

        Called after the decision outcome is known.

        Args:
            performance: Measured performance (higher = better)
        """
        if not self.records:
            return

        last_record = self.records[-1]
        last_record.performance_result = performance

        # Update cached statistics
        self._strategy_total_performance[last_record.strategy_used] += performance
        self._strategy_decision_count[last_record.strategy_used] += 1

    def apply_forgetting(self, factor: float) -> None:
        """
        Apply forgetting factor to all stored performances.

        This implements the decay mechanism from the thesis:
        Each old performance is multiplied by the factor,
        making recent decisions more influential.

        Args:
            factor: Forgetting factor lambda (0 < lambda <= 1)
                   1.0 = no forgetting, lower = faster forgetting
        """
        if factor <= 0 or factor > 1:
            raise ValueError("Forgetting factor must be in (0, 1]")

        # Apply decay to all stored performances
        for record in self.records:
            if record.performance_result is not None:
                record.performance_result *= factor

        # Invalidate and recalculate cached statistics
        self._cache_valid = False
        self._recalculate_statistics()

    def _recalculate_statistics(self) -> None:
        """Recalculate cached performance statistics."""
        self._strategy_total_performance.clear()
        self._strategy_decision_count.clear()

        for record in self.records:
            if record.performance_result is not None:
                self._strategy_total_performance[record.strategy_used] += record.performance_result
                self._strategy_decision_count[record.strategy_used] += 1

        self._cache_valid = True

    def get_strategy_performance(self, strategy_code: str) -> float:
        """
        Get average performance for a strategy.

        Args:
            strategy_code: Strategy code to query

        Returns:
            Average performance (0 if no data)
        """
        if not self._cache_valid:
            self._recalculate_statistics()

        count = self._strategy_decision_count.get(strategy_code, 0)
        if count == 0:
            return 0.0

        total = self._strategy_total_performance.get(strategy_code, 0.0)
        return total / count

    def get_all_strategy_performances(self) -> dict[str, float]:
        """
        Get average performance for all strategies.

        Returns:
            Dict mapping strategy code to average performance
        """
        if not self._cache_valid:
            self._recalculate_statistics()

        result = {}
        for strategy in self._strategy_decision_count:
            result[strategy] = self.get_strategy_performance(strategy)
        return result

    def get_strategy_usage_count(self, strategy_code: str) -> int:
        """Get how many times a strategy was used."""
        if not self._cache_valid:
            self._recalculate_statistics()
        return self._strategy_decision_count.get(strategy_code, 0)

    def get_recent_records(self, n: int = 10) -> list[DecisionRecord]:
        """Get the N most recent decision records."""
        return self.records[-n:] if len(self.records) >= n else self.records.copy()

    def get_records_by_strategy(self, strategy_code: str) -> list[DecisionRecord]:
        """Get all records where a specific strategy was used."""
        return [r for r in self.records if r.strategy_used == strategy_code]

    def find_similar_contexts(
        self, current_context: dict[str, Any], similarity_keys: list[str], max_results: int = 5
    ) -> list[DecisionRecord]:
        """
        Find past decisions made in similar contexts.

        This enables context-based learning by finding situations
        similar to the current one.

        Args:
            current_context: Current system state
            similarity_keys: Which context keys to compare
            max_results: Maximum records to return

        Returns:
            List of records with similar contexts
        """
        scored_records = []

        for record in self.records:
            if record.performance_result is None:
                continue

            # Calculate simple similarity score
            score = 0.0
            for key in similarity_keys:
                if key in current_context and key in record.context_state:
                    current_val = current_context[key]
                    past_val = record.context_state[key]

                    # Handle numeric values
                    if isinstance(current_val, (int, float)) and isinstance(past_val, (int, float)):
                        # Inverse of relative difference
                        if current_val == past_val == 0:
                            score += 1.0
                        else:
                            diff = abs(current_val - past_val) / max(
                                abs(current_val), abs(past_val), 1
                            )
                            score += 1.0 - min(diff, 1.0)
                    # Handle equality for other types
                    elif current_val == past_val:
                        score += 1.0

            scored_records.append((score, record))

        # Sort by score descending
        scored_records.sort(key=lambda x: x[0], reverse=True)

        return [r for _, r in scored_records[:max_results]]

    def clear(self) -> None:
        """Clear all stored decisions."""
        self.records.clear()
        self._decision_cycle = 0
        self._strategy_total_performance.clear()
        self._strategy_decision_count.clear()
        self._cache_valid = True

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "max_history": self.max_history,
            "decision_cycle": self._decision_cycle,
            "records": [r.to_dict() for r in self.records],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DecisionMemory":
        """Create from dictionary."""
        memory = cls(max_history=data.get("max_history", 100))
        memory._decision_cycle = data.get("decision_cycle", 0)
        memory.records = [DecisionRecord.from_dict(r) for r in data.get("records", [])]
        memory._cache_valid = False
        return memory

    def __len__(self) -> int:
        return len(self.records)

    def __repr__(self) -> str:
        return f"DecisionMemory(records={len(self.records)}, cycle={self._decision_cycle})"
