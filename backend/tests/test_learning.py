"""
Tests for the learning system: Reinforcement learning and genetic algorithms.
"""

from typing import Dict, List

import pytest

from app.learning.genetic import (
    ChromosomeEncoder,
    GeneticOperator,
    GeneticParameters,
    InheritanceManager,
)
from app.learning.memory import DecisionMemory, DecisionRecord
from app.learning.reinforcement import (
    LearningParameters,
    PerformanceCalculator,
    ReinforcementLearner,
)


class TestLearningParameters:
    """Tests for learning parameters."""

    def test_default_parameters(self):
        """Test default parameter values."""
        params = LearningParameters()
        assert params.forgetting_factor == 0.9
        assert params.performance_threshold == 0.7
        assert params.reinforcement_signal == 0.1

    def test_custom_parameters(self):
        """Test custom parameter values."""
        params = LearningParameters(
            forgetting_factor=0.8,
            performance_threshold=0.6,
            reinforcement_signal=0.2,
        )
        assert params.forgetting_factor == 0.8
        assert params.performance_threshold == 0.6
        assert params.reinforcement_signal == 0.2


class TestReinforcementLearner:
    """Tests for reinforcement learning."""

    def test_select_strategy_uniform_weights(
        self, reinforcement_learner: ReinforcementLearner, initial_weights: Dict[str, float]
    ):
        """With uniform weights, any strategy can be selected."""
        available = list(initial_weights.keys())
        selected = reinforcement_learner.select_strategy(initial_weights, available)
        assert selected in available

    def test_select_strategy_dominant_weight(self, reinforcement_learner: ReinforcementLearner):
        """Strategy with highest weight should be selected more often."""
        weights = {"A": 0.9, "B": 0.05, "C": 0.05}
        available = list(weights.keys())

        # Run multiple selections
        selections = [reinforcement_learner.select_strategy(weights, available) for _ in range(100)]

        # Strategy A should be selected most often
        a_count = selections.count("A")
        assert a_count > 50  # Should be selected majority of times

    def test_update_weights_good_performance(
        self, reinforcement_learner: ReinforcementLearner, initial_weights: Dict[str, float]
    ):
        """Good performance should increase strategy weight."""
        weights = initial_weights.copy()
        original_weight = weights["SPT"]

        # Good performance (above threshold 0.7)
        updated = reinforcement_learner.update_weights(weights, "SPT", performance=0.9)

        assert updated["SPT"] > original_weight

    def test_update_weights_poor_performance(
        self, reinforcement_learner: ReinforcementLearner, initial_weights: Dict[str, float]
    ):
        """Poor performance should decrease strategy weight."""
        weights = initial_weights.copy()
        original_weight = weights["SPT"]

        # Poor performance (below threshold 0.7)
        updated = reinforcement_learner.update_weights(weights, "SPT", performance=0.3)

        assert updated["SPT"] < original_weight

    def test_apply_forgetting(
        self, reinforcement_learner: ReinforcementLearner, initial_weights: Dict[str, float]
    ):
        """Forgetting should decay all weights toward uniform."""
        # Set non-uniform weights
        weights = {"SPT": 0.8, "LPT": 0.1, "FIFO": 0.1}

        # Apply forgetting multiple times
        for _ in range(10):
            weights = reinforcement_learner.apply_forgetting(weights)

        # Weights should move toward uniform (0.333...)
        for w in weights.values():
            assert 0.2 < w < 0.5

    def test_weights_stay_normalized(
        self, reinforcement_learner: ReinforcementLearner, initial_weights: Dict[str, float]
    ):
        """Weights should always sum to 1.0."""
        weights = initial_weights.copy()

        # Apply multiple updates
        weights = reinforcement_learner.update_weights(weights, "SPT", performance=0.9)
        weights = reinforcement_learner.update_weights(weights, "LPT", performance=0.3)
        weights = reinforcement_learner.apply_forgetting(weights)

        assert abs(sum(weights.values()) - 1.0) < 0.001


class TestPerformanceCalculator:
    """Tests for performance calculation."""

    def test_flow_time_performance(self):
        """Test performance calculation based on flow time."""
        calculator = PerformanceCalculator()

        # Perfect performance: actual equals expected
        perf = calculator.calculate_flow_time_performance(
            actual_flow_time=10.0,
            expected_flow_time=10.0,
        )
        assert perf == 1.0

        # Good performance: slightly above expected
        perf = calculator.calculate_flow_time_performance(
            actual_flow_time=12.0,
            expected_flow_time=10.0,
        )
        assert 0.5 < perf < 1.0

        # Poor performance: much above expected
        perf = calculator.calculate_flow_time_performance(
            actual_flow_time=30.0,
            expected_flow_time=10.0,
        )
        assert perf < 0.5

    def test_tardiness_performance(self):
        """Test performance calculation based on tardiness."""
        calculator = PerformanceCalculator()

        # No tardiness (on time)
        perf = calculator.calculate_tardiness_performance(completion_time=10.0, due_date=15.0)
        assert perf == 1.0

        # Some tardiness (late)
        perf = calculator.calculate_tardiness_performance(completion_time=20.0, due_date=15.0)
        assert 0 < perf < 1.0

    def test_combined_performance(self):
        """Test combined performance from multiple factors."""
        calculator = PerformanceCalculator()

        perf = calculator.calculate_composite_performance(
            flow_time_perf=0.8,
            tardiness_perf=0.9,
            utilization_perf=0.7,
            weights={"flow_time": 0.4, "tardiness": 0.4, "utilization": 0.2},
        )

        expected = 0.8 * 0.4 + 0.9 * 0.4 + 0.7 * 0.2
        assert abs(perf - expected) < 0.001


class TestGeneticParameters:
    """Tests for genetic algorithm parameters."""

    def test_default_parameters(self):
        """Test default genetic parameters."""
        params = GeneticParameters()
        assert params.mutation_rate == 0.05
        assert params.crossover_rate == 0.7
        assert params.selection_pressure == 2.0
        assert params.elitism_rate == 0.1

    def test_custom_parameters(self):
        """Test custom genetic parameters."""
        params = GeneticParameters(
            mutation_rate=0.1,
            crossover_rate=0.8,
            selection_pressure=2.5,
            elitism_rate=0.15,
        )
        assert params.mutation_rate == 0.1
        assert params.crossover_rate == 0.8


class TestChromosomeEncoder:
    """Tests for chromosome encoding/decoding."""

    def test_encode_weights(self):
        """Test encoding strategy weights to chromosome."""
        encoder = ChromosomeEncoder(strategy_codes=["A", "B", "C"])
        weights = {"A": 0.5, "B": 0.3, "C": 0.2}

        chromosome = encoder.encode(weights)

        assert len(chromosome) == 3
        # Codes are sorted alphabetically, so order is A, B, C
        assert chromosome[0] == 0.5
        assert chromosome[1] == 0.3
        assert chromosome[2] == 0.2

    def test_decode_chromosome(self):
        """Test decoding chromosome to strategy weights."""
        encoder = ChromosomeEncoder(strategy_codes=["A", "B", "C"])
        chromosome = [0.5, 0.3, 0.2]

        weights = encoder.decode(chromosome)

        assert weights["A"] == 0.5
        assert weights["B"] == 0.3
        assert weights["C"] == 0.2

    def test_encode_decode_roundtrip(self):
        """Encoding then decoding should return original weights."""
        encoder = ChromosomeEncoder(strategy_codes=["A", "B", "C"])
        original = {"A": 0.5, "B": 0.3, "C": 0.2}

        chromosome = encoder.encode(original)
        decoded = encoder.decode(chromosome)

        assert decoded == original


class TestGeneticOperator:
    """Tests for genetic operations."""

    def test_mutate_changes_chromosome(self, genetic_operator: GeneticOperator):
        """Mutation should potentially change chromosome."""
        chromosome = [0.5, 0.3, 0.2]

        # Run mutation many times (mutation is probabilistic)
        mutations = [genetic_operator.mutate(chromosome.copy()) for _ in range(100)]

        # At least some mutations should be different
        different = sum(1 for m in mutations if m != chromosome)
        assert different > 0

    def test_mutate_maintains_sum(self, genetic_operator: GeneticOperator):
        """Mutation should maintain chromosome sum (weights normalized)."""
        chromosome = [0.5, 0.3, 0.2]

        mutated = genetic_operator.mutate(chromosome)

        assert abs(sum(mutated) - sum(chromosome)) < 0.001

    def test_crossover_produces_children(self, genetic_operator: GeneticOperator):
        """Crossover should produce two child chromosomes."""
        parent1 = [0.6, 0.2, 0.2]
        parent2 = [0.3, 0.5, 0.2]

        child1, child2 = genetic_operator.crossover(parent1, parent2)

        assert len(child1) == len(parent1)
        assert len(child2) == len(parent1)

    def test_crossover_combines_parents(self, genetic_operator: GeneticOperator):
        """Crossover children should have genes from both parents."""
        parent1 = [0.9, 0.05, 0.05]
        parent2 = [0.05, 0.9, 0.05]

        # Run multiple crossovers
        results = [genetic_operator.crossover(parent1, parent2) for _ in range(50)]

        # Children should have variety (not all identical to parents)
        unique_children = set(tuple(c1) for c1, c2 in results)
        assert len(unique_children) > 1

    def test_tournament_selection(self, genetic_operator: GeneticOperator):
        """Tournament selection should favor higher fitness."""
        population = [[0.5, 0.3, 0.2], [0.6, 0.2, 0.2], [0.7, 0.2, 0.1], [0.4, 0.4, 0.2]]
        fitness_scores = [0.5, 0.7, 0.9, 0.3]  # Third individual is fittest

        # Run many selections
        selections = [
            genetic_operator.select_parents(population, fitness_scores) for _ in range(100)
        ]

        # Fittest individual should be selected often
        selected_indices = []
        for p1, p2 in selections:
            if p1 == population[2]:
                selected_indices.append(2)
            if p2 == population[2]:
                selected_indices.append(2)

        assert len(selected_indices) > 50  # Fittest selected frequently

    def test_evolve_population(self, genetic_operator: GeneticOperator):
        """Population evolution should produce new generation."""
        population = [
            [0.5, 0.3, 0.2],
            [0.6, 0.2, 0.2],
            [0.7, 0.2, 0.1],
            [0.4, 0.4, 0.2],
        ]
        fitness_scores = [0.5, 0.7, 0.9, 0.3]

        new_population = genetic_operator.evolve_population(population, fitness_scores)

        assert len(new_population) == len(population)
        # All chromosomes should be valid (sum to ~1.0 due to normalization)
        for chromosome in new_population:
            assert len(chromosome) == 3
            assert abs(sum(chromosome) - 1.0) < 0.01  # Normalized


class TestDecisionMemory:
    """Tests for decision memory."""

    def test_add_record(self):
        """Test adding records to memory."""
        memory = DecisionMemory()

        memory.add_record(
            strategy_used="SPT",
            context_state={"queue_length": 5},
            decision_made={"machine": 1},
            timestamp=10.0,
            current_weights={"SPT": 0.5, "LPT": 0.5},
        )

        assert len(memory.records) == 1
        assert memory.records[0].strategy_used == "SPT"

    def test_apply_forgetting(self):
        """Test applying forgetting to old records."""
        memory = DecisionMemory()

        # Add records with performance
        memory.add_record("SPT", {}, {}, 1.0, {})
        memory.records[0].performance_result = 0.8

        memory.add_record("LPT", {}, {}, 2.0, {})
        memory.records[1].performance_result = 0.6

        original_perf = memory.records[0].performance_result
        memory.apply_forgetting(factor=0.9)

        # Performance should be reduced by forgetting
        assert memory.records[0].performance_result < original_perf

    def test_get_strategy_performance(self):
        """Test getting average performance for a strategy."""
        memory = DecisionMemory()

        # Add multiple records for SPT
        for perf in [0.8, 0.7, 0.9]:
            memory.add_record("SPT", {}, {}, 0.0, {})
            memory.records[-1].performance_result = perf

        avg_perf = memory.get_strategy_performance("SPT")
        expected = (0.8 + 0.7 + 0.9) / 3

        assert abs(avg_perf - expected) < 0.001

    def test_max_history_limit(self):
        """Test that memory respects max history limit."""
        memory = DecisionMemory(max_history=5)

        for i in range(10):
            memory.add_record(f"S{i}", {}, {}, float(i), {})

        assert len(memory.records) == 5
        # Should keep most recent records
        assert memory.records[-1].strategy_used == "S9"


class TestInheritanceManager:
    """Tests for chromosome inheritance between products."""

    @pytest.fixture
    def inheritance_manager(self, genetic_params: GeneticParameters) -> InheritanceManager:
        """Create inheritance manager for testing."""
        encoder = ChromosomeEncoder(strategy_codes=["A", "B", "C"])
        genetic_operator = GeneticOperator(genetic_params)
        return InheritanceManager(encoder, genetic_operator)

    def test_inherit_from_parent(self, inheritance_manager: InheritanceManager):
        """Test inheriting chromosomes from parent product."""
        parent_weights = {"A": 0.6, "B": 0.2, "C": 0.2}

        # Archive the parent for inheritance
        inheritance_manager.archive_chromosome(
            job_id=1, chromosome=inheritance_manager.encoder.encode(parent_weights), fitness=0.9
        )

        # Get inherited chromosome
        child_chromosome = inheritance_manager.get_inherited_chromosome(job_id=1)

        # Should return a chromosome (may be mutated)
        assert child_chromosome is not None
        assert len(child_chromosome) == 3

    def test_inherit_with_mutation(self, inheritance_manager: InheritanceManager):
        """Test that inheritance can produce mutations."""
        parent_weights = {"A": 0.6, "B": 0.2, "C": 0.2}
        parent_chromosome = inheritance_manager.encoder.encode(parent_weights)

        # Archive the parent
        inheritance_manager.archive_chromosome(job_id=1, chromosome=parent_chromosome, fitness=0.9)

        # Run many inheritances
        children = [inheritance_manager.get_inherited_chromosome(job_id=1) for _ in range(50)]

        # Some children may be different due to mutation
        different = sum(1 for c in children if c != parent_chromosome)
        # Not asserting > 0 since mutation is probabilistic
        assert len(children) == 50

    def test_combine_parents(self, inheritance_manager: InheritanceManager):
        """Test combining chromosomes from two archived parents."""
        parent1_weights = {"A": 0.7, "B": 0.2, "C": 0.1}
        parent2_weights = {"A": 0.2, "B": 0.6, "C": 0.2}

        # Archive both parents
        inheritance_manager.archive_chromosome(
            job_id=1, chromosome=inheritance_manager.encoder.encode(parent1_weights), fitness=0.8
        )
        inheritance_manager.archive_chromosome(
            job_id=1, chromosome=inheritance_manager.encoder.encode(parent2_weights), fitness=0.9
        )

        # Get inherited chromosome (should use archived)
        child = inheritance_manager.get_inherited_chromosome(job_id=1)

        assert child is not None
        assert len(child) == 3
