"""Testy pętli ewolucji i przeszukiwania losowego."""

from evolving_2d_creatures.evolution import Config, run_evolution, run_random_search
from evolving_2d_creatures.fitness import evaluate
from evolving_2d_creatures.genome import Genome


def test_evolution_is_reproducible_and_keeps_the_elite(tmp_path, monkeypatch):
    # Krótka symulacja, żeby test trwał sekundy
    monkeypatch.setattr(
        "evolving_2d_creatures.evolution.evaluate",
        lambda genome: evaluate(genome, seconds=1.0),
    )

    config = Config(seed=11, population=10, generations=3)
    history, best_genome, best_fitness = run_evolution(
        config, out_dir=tmp_path, verbose=False
    )
    again, _, _ = run_evolution(config, verbose=False)

    assert len(history) == 4
    assert history[-1]["evaluations"] == 40 == config.evaluations
    assert [r["best_fitness"] for r in history] == [r["best_fitness"] for r in again]

    # Elitaryzm: najlepszy w pokoleniu nigdy nie jest gorszy niż w poprzednim
    best = [row["best_fitness"] for row in history]
    assert best == sorted(best)

    assert Genome.load(tmp_path / "best.json") == best_genome
    assert evaluate(best_genome, seconds=1.0) == best_fitness
    assert (tmp_path / "history.csv").read_text().count("\n") == 5


def test_random_search_uses_exactly_the_budget(monkeypatch):
    monkeypatch.setattr(
        "evolving_2d_creatures.evolution.evaluate",
        lambda genome: evaluate(genome, seconds=0.5),
    )

    history, _, best = run_random_search(seed=1, evaluations=25, batch=10, verbose=False)

    assert [row["evaluations"] for row in history] == [10, 20, 25]
    assert history[-1]["best_so_far"] == best
