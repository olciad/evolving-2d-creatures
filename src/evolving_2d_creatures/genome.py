"""Genotyp stwora: graf, w którym węzły to stawy, a krawędzie to mięśnie.

Położenia stawów są zapisane w lokalnym układzie stwora (x w prawo, y w górę).
Długości mięśni są zapisane jako ułamki początkowej odległości między stawami,
dzięki czemu po mutacji położenia albo po krzyżowaniu mięsień nadal pasuje do
ciała. Faza jest ułamkiem cyklu mięśnia (0..1).
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import asdict, dataclass, field


# --- Kontrola rozmiaru -------------------------------------------------------

MIN_JOINTS = 3
MAX_JOINTS = 10
MAX_MUSCLES = 20

# Pole, w którym leżą stawy (układ lokalny stwora)
BODY_WIDTH = 200.0
BODY_HEIGHT = 150.0

# Stawy połączone mięśniem nie mogą leżeć bliżej ani dalej niż te granice
MIN_MUSCLE_LENGTH = 40.0
MAX_MUSCLE_LENGTH = 200.0

FRICTION_RANGE = (0.05, 2.0)
STRENGTH_RANGE = (10.0, 200.0)
EXTENDED_RATIO_RANGE = (0.8, 1.4)
CONTRACTED_RATIO_RANGE = (0.4, 1.0)
TIME_RANGE = (0.2, 2.0)


def clamp(value, bounds):
    low, high = bounds
    return max(low, min(high, value))


@dataclass
class JointGene:
    x: float
    y: float
    friction: float


@dataclass
class MuscleGene:
    a: int
    b: int
    extended_ratio: float
    contracted_ratio: float
    strength: float
    extension_time: float
    contraction_time: float
    phase: float

    def key(self):
        return (min(self.a, self.b), max(self.a, self.b))


@dataclass
class Genome:
    joints: list[JointGene] = field(default_factory=list)
    muscles: list[MuscleGene] = field(default_factory=list)

    # --- kopiowanie i zapis ---

    def copy(self):
        return Genome(
            [JointGene(**asdict(joint)) for joint in self.joints],
            [MuscleGene(**asdict(muscle)) for muscle in self.muscles],
        )

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        return cls(
            [JointGene(**joint) for joint in data["joints"]],
            [MuscleGene(**muscle) for muscle in data["muscles"]],
        )

    def save(self, path):
        with open(path, "w") as file:
            json.dump(self.to_dict(), file, indent=2)

    @classmethod
    def load(cls, path):
        with open(path) as file:
            return cls.from_dict(json.load(file))

    # --- graf ---

    def distance(self, a, b):
        return math.hypot(
            self.joints[a].x - self.joints[b].x,
            self.joints[a].y - self.joints[b].y,
        )

    def has_muscle(self, a, b):
        key = (min(a, b), max(a, b))
        return any(muscle.key() == key for muscle in self.muscles)

    def components(self):
        """Spójne składowe grafu jako lista zbiorów indeksów stawów."""
        neighbors = {index: set() for index in range(len(self.joints))}
        for muscle in self.muscles:
            neighbors[muscle.a].add(muscle.b)
            neighbors[muscle.b].add(muscle.a)

        seen = set()
        result = []
        for start in neighbors:
            if start in seen:
                continue
            component = {start}
            stack = [start]
            while stack:
                for other in neighbors[stack.pop()]:
                    if other not in component:
                        component.add(other)
                        stack.append(other)
            seen |= component
            result.append(component)
        return result

    def is_connected(self):
        return len(self.components()) == 1

    def is_valid(self):
        if not MIN_JOINTS <= len(self.joints) <= MAX_JOINTS:
            return False
        if not 1 <= len(self.muscles) <= MAX_MUSCLES:
            return False

        keys = set()
        for muscle in self.muscles:
            if muscle.a == muscle.b:
                return False
            if not (0 <= muscle.a < len(self.joints)):
                return False
            if not (0 <= muscle.b < len(self.joints)):
                return False
            if muscle.key() in keys:
                return False
            keys.add(muscle.key())

            length = self.distance(muscle.a, muscle.b)
            if not MIN_MUSCLE_LENGTH <= length <= MAX_MUSCLE_LENGTH:
                return False

        return self.is_connected()


# --- Losowe geny -------------------------------------------------------------

def random_joint(rng: random.Random):
    return JointGene(
        x=rng.uniform(0, BODY_WIDTH),
        y=rng.uniform(0, BODY_HEIGHT),
        friction=rng.uniform(*FRICTION_RANGE),
    )


def random_muscle(rng: random.Random, a, b):
    return MuscleGene(
        a=a,
        b=b,
        extended_ratio=rng.uniform(*EXTENDED_RATIO_RANGE),
        contracted_ratio=rng.uniform(*CONTRACTED_RATIO_RANGE),
        strength=rng.uniform(*STRENGTH_RANGE),
        extension_time=rng.uniform(*TIME_RANGE),
        contraction_time=rng.uniform(*TIME_RANGE),
        phase=rng.random(),
    )


def length_allowed(genome, a, b):
    return MIN_MUSCLE_LENGTH <= genome.distance(a, b) <= MAX_MUSCLE_LENGTH


def random_genome(rng: random.Random, min_joints=MIN_JOINTS, max_joints=6):
    """Losowy spójny stwór. Próbuje do skutku, bo nie każdy układ jest poprawny."""
    while True:
        genome = Genome()
        count = rng.randint(min_joints, max_joints)

        for _ in range(count):
            # Każdy kolejny staw doczepiamy mięśniem do jednego z poprzednich
            for _ in range(50):
                index = len(genome.joints)
                genome.joints.append(random_joint(rng))
                if index == 0:
                    break
                candidates = [
                    other for other in range(index)
                    if length_allowed(genome, index, other)
                ]
                if candidates:
                    other = rng.choice(candidates)
                    genome.muscles.append(random_muscle(rng, other, index))
                    break
                genome.joints.pop()

        # Kilka dodatkowych mięśni, żeby ciało nie było samym drzewem
        for _ in range(rng.randint(0, len(genome.joints))):
            if len(genome.muscles) >= MAX_MUSCLES or len(genome.joints) < 2:
                break
            a, b = rng.sample(range(len(genome.joints)), 2)
            if not genome.has_muscle(a, b) and length_allowed(genome, a, b):
                genome.muscles.append(random_muscle(rng, a, b))

        if genome.is_valid():
            return genome


def fixed_body_genome():
    """Ręcznie zbudowany stwór z 4 węzłów do wariantu ze stałym ciałem.

    Kwadrat z jedną przekątną. Sterowanie (skurcz, czasy, faza) ma wartości
    wyjściowe, które w tym wariancie podlegają ewolucji.
    """
    genome = Genome()

    for x, y in [(0, 0), (100, 0), (100, 100), (0, 100)]:
        genome.joints.append(JointGene(x=float(x), y=float(y), friction=0.8))

    for a, b in [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2)]:
        genome.muscles.append(MuscleGene(
            a=a,
            b=b,
            extended_ratio=1.0,
            contracted_ratio=0.7,
            strength=60.0,
            extension_time=1.0,
            contraction_time=1.0,
            phase=0.0,
        ))

    return genome
