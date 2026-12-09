"""Operatory genetyczne: mutacja parametrów, mutacja strukturalna, krzyżowanie.

Każdy operator zwraca nowy genotyp i nie zmienia rodziców. Jeśli wynik byłby
niepoprawny (niespójny graf, za krótki mięsień, przekroczone limity), operator
próbuje jeszcze raz, a w ostateczności zwraca kopię rodzica.
"""

import random
from dataclasses import replace

from evolving_2d_creatures.genome import (
    BODY_HEIGHT,
    BODY_WIDTH,
    CONTRACTED_RATIO_RANGE,
    EXTENDED_RATIO_RANGE,
    FRICTION_RANGE,
    MAX_JOINTS,
    MAX_MUSCLES,
    MIN_JOINTS,
    STRENGTH_RANGE,
    TIME_RANGE,
    Genome,
    MuscleGene,
    clamp,
    length_allowed,
    random_joint,
    random_muscle,
)


ATTEMPTS = 20

# Odchylenie mutacji jako ułamek szerokości zakresu parametru
MUTATION_SIGMA = 0.1
POSITION_SIGMA = 15.0
PHASE_SIGMA = 0.1

CONTROL_FIELDS = ("contracted_ratio", "extension_time", "contraction_time", "phase")


def perturb(rng, value, bounds):
    low, high = bounds
    return clamp(value + rng.gauss(0, MUTATION_SIGMA * (high - low)), bounds)


# --- Mutacja parametrów ------------------------------------------------------

def mutate_control(rng: random.Random, muscle: MuscleGene, rate):
    """Sterowanie mięśnia: głębokość skurczu, czasy i faza."""
    if rng.random() < rate:
        muscle.contracted_ratio = perturb(
            rng, muscle.contracted_ratio, CONTRACTED_RATIO_RANGE
        )
    if rng.random() < rate:
        muscle.extension_time = perturb(rng, muscle.extension_time, TIME_RANGE)
    if rng.random() < rate:
        muscle.contraction_time = perturb(rng, muscle.contraction_time, TIME_RANGE)
    if rng.random() < rate:
        muscle.phase = (muscle.phase + rng.gauss(0, PHASE_SIGMA)) % 1.0


def mutate_body(rng: random.Random, genome: Genome, rate):
    """Ciało: położenia i tarcie stawów, długość i siła mięśni."""
    for muscle in genome.muscles:
        if rng.random() < rate:
            muscle.extended_ratio = perturb(
                rng, muscle.extended_ratio, EXTENDED_RATIO_RANGE
            )
        if rng.random() < rate:
            muscle.strength = perturb(rng, muscle.strength, STRENGTH_RANGE)

    for index, joint in enumerate(genome.joints):
        if rng.random() < rate:
            joint.friction = perturb(rng, joint.friction, FRICTION_RANGE)

        if rng.random() < rate:
            old_position = (joint.x, joint.y)
            joint.x = clamp(joint.x + rng.gauss(0, POSITION_SIGMA), (0, BODY_WIDTH))
            joint.y = clamp(joint.y + rng.gauss(0, POSITION_SIGMA), (0, BODY_HEIGHT))

            # Przesunięcie nie może zepsuć długości mięśni tego stawu
            attached = [m for m in genome.muscles if index in (m.a, m.b)]
            if not all(length_allowed(genome, m.a, m.b) for m in attached):
                joint.x, joint.y = old_position


def mutate_parameters(rng: random.Random, genome: Genome, rate=0.15, body=True):
    child = genome.copy()

    for muscle in child.muscles:
        mutate_control(rng, muscle, rate)

    if body:
        mutate_body(rng, child, rate)

    return child


# --- Mutacja strukturalna ----------------------------------------------------

def add_joint(rng, genome):
    if len(genome.joints) >= MAX_JOINTS or len(genome.muscles) >= MAX_MUSCLES:
        return False

    index = len(genome.joints)
    genome.joints.append(random_joint(rng))

    candidates = [
        other for other in range(index) if length_allowed(genome, index, other)
    ]
    if not candidates:
        genome.joints.pop()
        return False

    # Nowy staw dostaje jeden albo dwa mięśnie
    count = min(len(candidates), rng.randint(1, 2), MAX_MUSCLES - len(genome.muscles))
    for other in rng.sample(candidates, count):
        genome.muscles.append(random_muscle(rng, other, index))

    return True


def remove_joint(rng, genome):
    if len(genome.joints) <= MIN_JOINTS:
        return False

    removed = rng.randrange(len(genome.joints))
    del genome.joints[removed]

    genome.muscles = [m for m in genome.muscles if removed not in (m.a, m.b)]
    for muscle in genome.muscles:
        muscle.a -= muscle.a > removed
        muscle.b -= muscle.b > removed

    return True


def add_muscle(rng, genome):
    if len(genome.muscles) >= MAX_MUSCLES:
        return False

    count = len(genome.joints)
    candidates = [
        (a, b)
        for a in range(count)
        for b in range(a + 1, count)
        if not genome.has_muscle(a, b) and length_allowed(genome, a, b)
    ]
    if not candidates:
        return False

    genome.muscles.append(random_muscle(rng, *rng.choice(candidates)))
    return True


def remove_muscle(rng, genome):
    if len(genome.muscles) <= 1:
        return False

    del genome.muscles[rng.randrange(len(genome.muscles))]
    return True


def rewire_muscle(rng, genome):
    """Przepina jeden koniec mięśnia do innego stawu."""
    muscle = rng.choice(genome.muscles)
    fixed, moved = (muscle.a, muscle.b) if rng.random() < 0.5 else (muscle.b, muscle.a)

    candidates = [
        other for other in range(len(genome.joints))
        if other not in (fixed, moved)
        and not genome.has_muscle(fixed, other)
        and length_allowed(genome, fixed, other)
    ]
    if not candidates:
        return False

    muscle.a, muscle.b = fixed, rng.choice(candidates)
    return True


STRUCTURAL_MUTATIONS = (
    add_joint,
    remove_joint,
    add_muscle,
    remove_muscle,
    rewire_muscle,
)


def mutate_structure(rng: random.Random, genome: Genome):
    """Jedna losowa zmiana struktury: dodanie, usunięcie albo zmiana połączenia."""
    for _ in range(ATTEMPTS):
        child = genome.copy()
        mutation = rng.choice(STRUCTURAL_MUTATIONS)

        if mutation(rng, child) and child.is_valid():
            return child

    return genome.copy()


# --- Krzyżowanie -------------------------------------------------------------

def random_fragment(rng, genome, size):
    """Losowy spójny fragment grafu o zadanej liczbie stawów."""
    neighbors = {index: set() for index in range(len(genome.joints))}
    for muscle in genome.muscles:
        neighbors[muscle.a].add(muscle.b)
        neighbors[muscle.b].add(muscle.a)

    fragment = [rng.randrange(len(genome.joints))]
    frontier = set(neighbors[fragment[0]])

    while len(fragment) < size and frontier:
        chosen = rng.choice(sorted(frontier))
        fragment.append(chosen)
        frontier |= neighbors[chosen]
        frontier -= set(fragment)

    return fragment


def copy_fragment(genome, fragment, child):
    """Dokleja do dziecka stawy fragmentu i mięśnie leżące w całości wewnątrz."""
    source = genome.copy()

    mapping = {}
    for old in fragment:
        mapping[old] = len(child.joints)
        child.joints.append(source.joints[old])

    for muscle in source.muscles:
        if muscle.a in mapping and muscle.b in mapping:
            muscle.a = mapping[muscle.a]
            muscle.b = mapping[muscle.b]
            child.muscles.append(muscle)

    return list(mapping.values())


def crossover_graph(rng: random.Random, parent_a: Genome, parent_b: Genome):
    """Wymiana fragmentów grafu: kawałek ciała A zszyty z kawałkiem ciała B.

    Z każdego rodzica bierzemy spójny fragment razem z jego mięśniami, a potem
    łączymy oba fragmenty jednym albo dwoma nowymi mięśniami między najbliższymi
    stawami. Parametry mięśni łączących pochodzą z losowych mięśni rodziców.
    """
    for _ in range(ATTEMPTS):
        size_a = rng.randint(1, min(len(parent_a.joints), MAX_JOINTS - 1))
        size_b = rng.randint(1, min(len(parent_b.joints), MAX_JOINTS - size_a))

        child = Genome()
        part_a = copy_fragment(parent_a, random_fragment(rng, parent_a, size_a), child)
        part_b = copy_fragment(parent_b, random_fragment(rng, parent_b, size_b), child)

        # Fragment B przesuwamy losowo, żeby nie lądował zawsze w tym samym miejscu
        shift_x = rng.gauss(0, BODY_WIDTH / 4)
        shift_y = rng.gauss(0, BODY_HEIGHT / 4)
        for index in part_b:
            joint = child.joints[index]
            joint.x = clamp(joint.x + shift_x, (0, BODY_WIDTH))
            joint.y = clamp(joint.y + shift_y, (0, BODY_HEIGHT))

        bridges = sorted(
            (
                (a, b) for a in part_a for b in part_b
                if length_allowed(child, a, b)
            ),
            key=lambda pair: child.distance(*pair),
        )
        if not bridges:
            continue

        donors = parent_a.muscles + parent_b.muscles
        for a, b in bridges[:rng.randint(1, 2)]:
            child.muscles.append(replace(rng.choice(donors), a=a, b=b))

        del child.muscles[MAX_MUSCLES:]

        if child.is_valid():
            return child

    return parent_a.copy()


def crossover_control(rng: random.Random, parent_a: Genome, parent_b: Genome):
    """Krzyżowanie dla stałego ciała: jednorodna wymiana sterowania mięśni."""
    child = parent_a.copy()

    for muscle, other in zip(child.muscles, parent_b.muscles):
        if rng.random() < 0.5:
            for name in CONTROL_FIELDS:
                setattr(muscle, name, getattr(other, name))

    return child
