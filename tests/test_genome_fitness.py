"""Testy genotypu, budowania stwora i fitnessu.

Uruchamianie: uv run --with pytest pytest tests
"""

import random

from evolving_2d_creatures.fitness import GROUND_TOP_Y, START_X, create_world, evaluate
from evolving_2d_creatures.genome import Genome, fixed_body_genome, random_genome


def test_random_genomes_are_valid():
    rng = random.Random(0)
    for _ in range(200):
        assert random_genome(rng).is_valid()


def test_fixed_body_is_valid_and_has_four_joints():
    genome = fixed_body_genome()
    assert genome.is_valid()
    assert len(genome.joints) == 4


def test_genome_survives_json_roundtrip(tmp_path):
    genome = random_genome(random.Random(1))
    genome.save(tmp_path / "genome.json")
    assert Genome.load(tmp_path / "genome.json") == genome


def test_every_creature_starts_in_the_same_place():
    rng = random.Random(6)
    for _ in range(20):
        creature, _ = create_world(random_genome(rng))
        xs = [joint.body.position.x for joint in creature.joints]
        lowest = max(joint.body.position.y for joint in creature.joints)

        assert abs(sum(xs) / len(xs) - START_X) < 1e-6
        # Najniższy staw (promień 5) dotyka podłoża
        assert abs(lowest - (GROUND_TOP_Y - 5)) < 1e-6


def test_fitness_is_deterministic():
    genome = random_genome(random.Random(7))

    assert evaluate(genome, seconds=2) == evaluate(genome, seconds=2)


def test_fitness_rewards_moving_right_and_punishes_moving_left():
    rng = random.Random(8)
    scores = [evaluate(random_genome(rng), seconds=2) for _ in range(20)]

    # Są stwory idące w obie strony
    assert min(scores) < 0 < max(scores)

    # Lustrzane odbicie stwora idzie tak samo daleko, ale w przeciwną stronę
    genome = random_genome(random.Random(8))
    mirrored = genome.copy()
    for joint in mirrored.joints:
        joint.x = -joint.x

    assert abs(evaluate(mirrored, seconds=2) + evaluate(genome, seconds=2)) < 1e-6


def test_motionless_creature_scores_about_zero():
    genome = fixed_body_genome()
    for muscle in genome.muscles:
        muscle.contracted_ratio = muscle.extended_ratio  # mięśnie nie pracują

    assert abs(evaluate(genome, seconds=3)) < 1.0
