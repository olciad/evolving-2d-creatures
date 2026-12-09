"""Pętla ewolucji (turniej + elitaryzm) i baseline z przeszukiwaniem losowym.

Oba algorytmy zapisują historię w tym samym formacie, jeden wiersz na pokolenie
(w przeszukiwaniu losowym "pokolenie" to kolejna paczka losowych stworów), żeby
dało się je potem porównać na jednym wykresie przy tym samym budżecie ocen.
"""

import csv
import json
import random
import statistics
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from evolving_2d_creatures.fitness import evaluate
from evolving_2d_creatures.genome import fixed_body_genome, random_genome
from evolving_2d_creatures.operators import (
    crossover_control,
    crossover_graph,
    mutate_parameters,
    mutate_structure,
)


VARIANTS = ("full", "fixed")

HISTORY_FIELDS = (
    "generation",
    "evaluations",
    "best_fitness",
    "mean_fitness",
    "median_fitness",
    "best_so_far",
    "mean_joints",
    "mean_muscles",
    "best_joints",
    "best_muscles",
    "seconds",
)


@dataclass
class Config:
    variant: str = "full"        # "full": ciało i sterowanie, "fixed": samo sterowanie
    seed: int = 0
    population: int = 100
    generations: int = 50        # pokolenie zerowe + tyle kolejnych
    tournament_size: int = 3
    elites: int = 2
    crossover_rate: float = 0.7  # plan B z karty projektu: 0.0, czyli sama mutacja
    parameter_rate: float = 0.15
    structural_rate: float = 0.2

    @property
    def evaluations(self):
        return self.population * (self.generations + 1)


# --- Elementy algorytmu ------------------------------------------------------

def initial_population(rng, config: Config):
    if config.variant == "fixed":
        # To samo ciało, losowe sterowanie
        base = fixed_body_genome()
        return [
            mutate_parameters(rng, base, rate=1.0, body=False)
            for _ in range(config.population)
        ]

    return [random_genome(rng) for _ in range(config.population)]


def tournament(rng, population, fitnesses, size):
    contestants = rng.sample(range(len(population)), size)
    return population[max(contestants, key=lambda index: fitnesses[index])]


def make_child(rng, population, fitnesses, config: Config):
    fixed = config.variant == "fixed"

    child = tournament(rng, population, fitnesses, config.tournament_size)

    if rng.random() < config.crossover_rate:
        other = tournament(rng, population, fitnesses, config.tournament_size)
        crossover = crossover_control if fixed else crossover_graph
        child = crossover(rng, child, other)

    child = mutate_parameters(rng, child, config.parameter_rate, body=not fixed)

    if not fixed and rng.random() < config.structural_rate:
        child = mutate_structure(rng, child)

    return child


def next_generation(rng, population, fitnesses, config: Config):
    ranked = sorted(
        range(len(population)),
        key=lambda index: fitnesses[index],
        reverse=True,
    )

    children = [population[index].copy() for index in ranked[:config.elites]]

    while len(children) < config.population:
        children.append(make_child(rng, population, fitnesses, config))

    return children


# --- Historia ----------------------------------------------------------------

def history_row(generation, evaluations, population, fitnesses, best_so_far, started):
    best_index = max(range(len(population)), key=lambda index: fitnesses[index])

    return {
        "generation": generation,
        "evaluations": evaluations,
        "best_fitness": fitnesses[best_index],
        "mean_fitness": statistics.mean(fitnesses),
        "median_fitness": statistics.median(fitnesses),
        "best_so_far": best_so_far,
        "mean_joints": statistics.mean(len(g.joints) for g in population),
        "mean_muscles": statistics.mean(len(g.muscles) for g in population),
        "best_joints": len(population[best_index].joints),
        "best_muscles": len(population[best_index].muscles),
        "seconds": time.perf_counter() - started,
    }


def print_row(row):
    print(
        f"pok. {row['generation']:3d} | "
        f"najlepszy {row['best_fitness']:8.1f} | "
        f"średni {row['mean_fitness']:7.1f} | "
        f"rekord {row['best_so_far']:8.1f} | "
        f"stawy {row['mean_joints']:4.1f} | "
        f"{row['seconds']:6.0f} s",
        flush=True,
    )


def save_run(out_dir, history, best_genome, settings):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(out_dir / "history.csv", "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=HISTORY_FIELDS)
        writer.writeheader()
        writer.writerows(history)

    best_genome.save(out_dir / "best.json")

    with open(out_dir / "config.json", "w") as file:
        json.dump(settings, file, indent=2)


# --- Przebiegi ---------------------------------------------------------------

def run_evolution(config: Config, map_function=map, out_dir=None, verbose=True):
    """Jeden przebieg ewolucji. Zwraca (historia, najlepszy genotyp, jego fitness).

    map_function pozwala podać np. Pool.map, żeby oceniać osobniki równolegle.
    """
    rng = random.Random(config.seed)
    started = time.perf_counter()

    population = initial_population(rng, config)
    history = []
    best_genome, best_fitness = None, float("-inf")

    for generation in range(config.generations + 1):
        fitnesses = list(map_function(evaluate, population))

        for genome, fitness in zip(population, fitnesses):
            if fitness > best_fitness:
                best_genome, best_fitness = genome.copy(), fitness

        row = history_row(
            generation,
            (generation + 1) * config.population,
            population,
            fitnesses,
            best_fitness,
            started,
        )
        history.append(row)
        if verbose:
            print_row(row)

        if generation < config.generations:
            population = next_generation(rng, population, fitnesses, config)

    if out_dir is not None:
        save_run(out_dir, history, best_genome, {"algorithm": "evolution", **asdict(config)})

    return history, best_genome, best_fitness


def run_random_search(
    seed=0,
    evaluations=5100,
    batch=100,
    map_function=map,
    out_dir=None,
    verbose=True,
):
    """Baseline: tyle samo ocen co ewolucja, ale same losowe stwory."""
    rng = random.Random(seed)
    started = time.perf_counter()

    history = []
    best_genome, best_fitness = None, float("-inf")
    done = 0

    while done < evaluations:
        population = [random_genome(rng) for _ in range(min(batch, evaluations - done))]
        fitnesses = list(map_function(evaluate, population))
        done += len(population)

        for genome, fitness in zip(population, fitnesses):
            if fitness > best_fitness:
                best_genome, best_fitness = genome.copy(), fitness

        row = history_row(len(history), done, population, fitnesses, best_fitness, started)
        history.append(row)
        if verbose:
            print_row(row)

    if out_dir is not None:
        settings = {
            "algorithm": "random_search",
            "seed": seed,
            "evaluations": evaluations,
            "batch": batch,
        }
        save_run(out_dir, history, best_genome, settings)

    return history, best_genome, best_fitness
