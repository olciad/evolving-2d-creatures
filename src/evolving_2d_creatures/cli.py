"""Wiersz poleceń: przebieg ewolucji, baseline, cały eksperyment, pomiar czasu, podgląd."""

import argparse
import os
import random
import statistics
import time
from multiprocessing import Pool
from pathlib import Path

from evolving_2d_creatures.evolution import (
    VARIANTS,
    Config,
    run_evolution,
    run_random_search,
)
from evolving_2d_creatures.fitness import SIMULATION_SECONDS, evaluate
from evolving_2d_creatures.genome import Genome, random_genome


DEFAULT_WORKERS = max(1, (os.cpu_count() or 2) - 1)


def add_common(parser):
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=Path, default=None, help="katalog na wyniki")
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)


def add_evolution_options(parser):
    parser.add_argument("--population", type=int, default=100)
    parser.add_argument("--generations", type=int, default=50)
    parser.add_argument("--tournament", type=int, default=3)
    parser.add_argument("--elites", type=int, default=2)
    parser.add_argument("--crossover-rate", type=float, default=0.7)
    parser.add_argument("--parameter-rate", type=float, default=0.15)
    parser.add_argument("--structural-rate", type=float, default=0.2)


def config_from(args, variant, seed):
    return Config(
        variant=variant,
        seed=seed,
        population=args.population,
        generations=args.generations,
        tournament_size=args.tournament,
        elites=args.elites,
        crossover_rate=args.crossover_rate,
        parameter_rate=args.parameter_rate,
        structural_rate=args.structural_rate,
    )


def command_evolve(args):
    config = config_from(args, args.variant, args.seed)
    out_dir = args.out or Path("results") / args.variant / f"seed_{args.seed}"

    with Pool(args.workers) as pool:
        _, _, best = run_evolution(config, pool.map, out_dir)

    print(f"Najlepszy fitness: {best:.1f}. Wyniki: {out_dir}")


def command_random(args):
    out_dir = args.out or Path("results") / "random" / f"seed_{args.seed}"

    with Pool(args.workers) as pool:
        _, _, best = run_random_search(
            args.seed, args.evaluations, args.batch, pool.map, out_dir
        )

    print(f"Najlepszy fitness: {best:.1f}. Wyniki: {out_dir}")


def command_experiment(args):
    """Cały eksperyment z karty: ziarna x (pełna ewolucja, stałe ciało, baseline)."""
    root = args.out or Path("results")
    summary = []

    with Pool(args.workers) as pool:
        for seed in range(args.seeds):
            for variant in VARIANTS:
                print(f"\n=== {variant}, ziarno {seed} ===")
                config = config_from(args, variant, seed)
                _, _, best = run_evolution(
                    config, pool.map, root / variant / f"seed_{seed}"
                )
                summary.append((variant, seed, best))

            print(f"\n=== random, ziarno {seed} ===")
            _, _, best = run_random_search(
                seed,
                config.evaluations,
                args.population,
                pool.map,
                root / "random" / f"seed_{seed}",
            )
            summary.append(("random", seed, best))

    print("\nPodsumowanie (najlepszy fitness w przebiegu):")
    for name in (*VARIANTS, "random"):
        values = [best for variant, _, best in summary if variant == name]
        print(
            f"  {name:7s} średnio {statistics.mean(values):8.1f}   "
            + "  ".join(f"{value:8.1f}" for value in values)
        )


def command_benchmark(args):
    """Pomiar czasu jednej oceny na losowych stworach, na jednym rdzeniu."""
    rng = random.Random(args.seed)
    genomes = [random_genome(rng) for _ in range(args.count)]

    times = []
    for genome in genomes:
        started = time.perf_counter()
        evaluate(genome)
        times.append(time.perf_counter() - started)

    mean = statistics.mean(times)
    print(f"Ocen: {args.count}, symulacja {SIMULATION_SECONDS:.0f} s każda")
    print(
        f"Czas jednej oceny: średnio {mean * 1000:.0f} ms, "
        f"mediana {statistics.median(times) * 1000:.0f} ms, "
        f"max {max(times) * 1000:.0f} ms"
    )
    print(f"Przebieg 5100 ocen: ok. {mean * 5100 / 60:.1f} min na jednym rdzeniu")


def command_view(args):
    # Import tutaj, żeby przebiegi bez okna nie ładowały pygame
    from evolving_2d_creatures.viewer import view

    genome = Genome.load(args.genome)
    print(f"Fitness: {evaluate(genome):.1f}")
    view(genome)


def build_parser():
    parser = argparse.ArgumentParser(prog="evolving-2d-creatures")
    commands = parser.add_subparsers(dest="command", required=True)

    evolve = commands.add_parser("evolve", help="jeden przebieg ewolucji")
    evolve.add_argument("--variant", choices=VARIANTS, default="full")
    add_common(evolve)
    add_evolution_options(evolve)
    evolve.set_defaults(run=command_evolve)

    baseline = commands.add_parser("random", help="baseline: przeszukiwanie losowe")
    baseline.add_argument("--evaluations", type=int, default=5100)
    baseline.add_argument("--batch", type=int, default=100)
    add_common(baseline)
    baseline.set_defaults(run=command_random)

    experiment = commands.add_parser("experiment", help="wszystkie przebiegi z karty")
    experiment.add_argument("--seeds", type=int, default=5)
    experiment.add_argument("--out", type=Path, default=None)
    experiment.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    add_evolution_options(experiment)
    experiment.set_defaults(run=command_experiment)

    benchmark = commands.add_parser("benchmark", help="pomiar czasu jednej oceny")
    benchmark.add_argument("--count", type=int, default=100)
    benchmark.add_argument("--seed", type=int, default=0)
    benchmark.set_defaults(run=command_benchmark)

    viewer = commands.add_parser("view", help="podgląd zapisanego stwora")
    viewer.add_argument("genome", type=Path, help="plik best.json")
    viewer.set_defaults(run=command_view)

    return parser


def main():
    args = build_parser().parse_args()
    args.run(args)
