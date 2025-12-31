#!/usr/bin/env python3
"""
Genetic Algorithm Optimization Example.

Demonstrates how to use genetic algorithms to evolve
optimal strategy weights for scheduling.
"""

import sys
from pathlib import Path
import random

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent.parent / "backend" / "src"))

from flexshop.learning.genetic import GeneticOperators, Population, Individual
from flexshop.strategies import PRODUCT_STRATEGIES


def evaluate_fitness(individual: Individual) -> float:
    """
    Evaluate fitness of an individual.

    In a real scenario, this would run simulations with the
    individual's strategy weights and measure performance.
    Here we use a simplified fitness function.
    """
    weights = individual.genes

    # Simulate fitness based on strategy balance
    # Favor moderate weights over extreme weights
    variance = sum((w - 1/len(weights)) ** 2 for w in weights) / len(weights)
    balance_score = 1.0 - variance * 10

    # Favor SPT-like strategies (index 0) for throughput
    spt_bonus = weights[0] * 0.2 if len(weights) > 0 else 0

    # Add some noise to simulate stochastic evaluation
    noise = random.gauss(0, 0.05)

    return max(0, min(1, balance_score + spt_bonus + noise))


def main():
    """Run genetic algorithm optimization."""
    print("=" * 60)
    print("  FlexShop - Genetic Algorithm Optimization")
    print("=" * 60)
    print()

    # Setup
    strategy_names = list(PRODUCT_STRATEGIES.keys())
    num_genes = len(strategy_names)
    population_size = 20
    num_generations = 50

    print(f"Optimizing weights for {num_genes} strategies:")
    for name in strategy_names:
        print(f"  - {name}")
    print()

    # Create genetic operators
    operators = GeneticOperators(
        mutation_rate=0.1,
        crossover_rate=0.8,
        mutation_strength=0.2
    )

    # Create initial population
    population = Population.random(
        size=population_size,
        gene_count=num_genes,
        strategy_names=tuple(strategy_names)
    )

    print(f"Initial population: {len(population.individuals)} individuals")
    print()

    # Evolution loop
    print("Starting evolution...")
    print("-" * 40)

    best_fitness_history = []

    for generation in range(num_generations):
        # Evaluate fitness
        for individual in population.individuals:
            individual.fitness = evaluate_fitness(individual)

        # Track best
        best = max(population.individuals, key=lambda i: i.fitness)
        best_fitness_history.append(best.fitness)

        if generation % 10 == 0 or generation == num_generations - 1:
            avg_fitness = sum(i.fitness for i in population.individuals) / len(population.individuals)
            print(f"Generation {generation:3d}: best={best.fitness:.4f}, avg={avg_fitness:.4f}")

        # Select parents
        tournament_size = 3
        parents = []
        for _ in range(population_size):
            tournament = random.sample(population.individuals, tournament_size)
            winner = max(tournament, key=lambda i: i.fitness)
            parents.append(winner)

        # Create next generation
        next_gen = []

        # Elitism: keep best 2
        sorted_pop = sorted(population.individuals, key=lambda i: i.fitness, reverse=True)
        next_gen.extend(sorted_pop[:2])

        # Create rest through crossover and mutation
        while len(next_gen) < population_size:
            parent1, parent2 = random.sample(parents, 2)

            # Crossover
            if random.random() < operators.crossover_rate:
                child1_genes, child2_genes = operators.uniform_crossover(
                    parent1.genes, parent2.genes
                )
            else:
                child1_genes = parent1.genes
                child2_genes = parent2.genes

            # Mutation
            child1_genes = operators.gaussian_mutation(list(child1_genes))
            child2_genes = operators.gaussian_mutation(list(child2_genes))

            next_gen.append(Individual(genes=tuple(child1_genes), strategy_names=parent1.strategy_names))
            if len(next_gen) < population_size:
                next_gen.append(Individual(genes=tuple(child2_genes), strategy_names=parent2.strategy_names))

        population = Population(individuals=next_gen)

    print("-" * 40)
    print()

    # Final results
    print("Evolution complete!")
    print()

    # Best individual
    best = max(population.individuals, key=lambda i: i.fitness)
    print(f"Best fitness: {best.fitness:.4f}")
    print()
    print("Optimized strategy weights:")
    for name, weight in zip(strategy_names, best.genes):
        bar = "█" * int(weight * 30)
        print(f"  {name:6s}: {weight:.4f} {bar}")
    print()

    # Show fitness improvement
    initial_best = best_fitness_history[0]
    final_best = best_fitness_history[-1]
    improvement = (final_best - initial_best) / initial_best * 100
    print(f"Fitness improvement: {improvement:+.1f}%")


if __name__ == "__main__":
    main()
