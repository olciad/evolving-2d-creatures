"""Testy operatorów genetycznych."""

import random

from evolving_2d_creatures.genome import (
    MAX_JOINTS,
    MAX_MUSCLES,
    fixed_body_genome,
    random_genome,
)
from evolving_2d_creatures.operators import (
    crossover_control,
    crossover_graph,
    mutate_parameters,
    mutate_structure,
)


def body_of(genome):
    """Wszystko, co w wariancie ze stałym ciałem ma się nie zmieniać."""
    return (
        [(j.x, j.y, j.friction) for j in genome.joints],
        [(m.a, m.b, m.extended_ratio, m.strength) for m in genome.muscles],
    )


def test_operators_keep_genomes_valid_and_within_limits():
    rng = random.Random(2)
    population = [random_genome(rng) for _ in range(20)]

    # Wiele rund, żeby stwory zdążyły dojść do limitów rozmiaru
    for _ in range(40):
        children = []
        for _ in range(len(population)):
            a, b = rng.sample(population, 2)
            child = crossover_graph(rng, a, b)
            child = mutate_parameters(rng, child, rate=0.5)
            child = mutate_structure(rng, child)

            assert child.is_valid()
            assert len(child.joints) <= MAX_JOINTS
            assert len(child.muscles) <= MAX_MUSCLES
            children.append(child)
        population = children


def test_operators_do_not_modify_parents():
    rng = random.Random(3)
    a, b = random_genome(rng), random_genome(rng)
    a_before, b_before = a.copy(), b.copy()

    crossover_graph(rng, a, b)
    crossover_control(rng, a, b)
    mutate_parameters(rng, a, rate=1.0)
    mutate_structure(rng, a)

    assert a == a_before
    assert b == b_before


def test_structural_mutation_changes_the_graph():
    rng = random.Random(4)
    genome = random_genome(rng)
    shape = lambda g: (len(g.joints), sorted(m.key() for m in g.muscles))

    assert any(shape(mutate_structure(rng, genome)) != shape(genome) for _ in range(20))


def test_fixed_variant_never_changes_the_body():
    rng = random.Random(5)
    base = fixed_body_genome()

    a = mutate_parameters(rng, base, rate=1.0, body=False)
    b = mutate_parameters(rng, base, rate=1.0, body=False)
    child = crossover_control(rng, a, b)

    assert body_of(a) == body_of(base)
    assert body_of(child) == body_of(base)
    assert a != base
