"""Ocena osobnika bez okna.

Fitness to droga, jaką środek masy stwora przebył w prawo od miejsca startu
w ustalonym czasie. Ruch w lewo daje wynik ujemny. Każdy osobnik jest oceniany w identycznym świecie:
to samo podłoże, ta sama grawitacja, ta sama pozycja początkowa i ten sam czas.
"""

import math

import pymunk

from evolving_2d_creatures.genome import Genome
from evolving_2d_creatures.phenotype import build_creature


# Świat fizyczny (takie same wartości jak w test_visualization.py)
GRAVITY = (0, 400)
SPACE_ITERATIONS = 30
GROUND_TOP_Y = 495
GROUND_FRICTION = 0.8
GROUND_HALF_WIDTH = 100_000
# Podłoże jest grube, bo przez cienki odcinek stawy potrafiły przelecieć
GROUND_THICKNESS = 500

# Ocena
SIMULATION_SECONDS = 15.0
START_X = 500

# Krok fizyki. Przy jednym kroku 1/60 s sprężyny (zwłaszcza kątowe) są
# numerycznie niestabilne i większość losowych stworów wybucha, dlatego każda
# klatka 1/60 s jest liczona w kilku mniejszych krokach.
FRAME_DT = 1 / 60
SUBSTEPS = 8
DT = FRAME_DT / SUBSTEPS

# Zabezpieczenia przed stworami, które "wygrywają" wybuchem symulacji
MAX_JOINT_SPEED = 3000.0
MAX_HEIGHT_ABOVE_GROUND = 1500.0
MAX_DEPTH_BELOW_GROUND = 50.0
EXPLODED_FITNESS = -1000.0


def create_space():
    space = pymunk.Space()
    space.iterations = SPACE_ITERATIONS
    space.gravity = GRAVITY

    ground_body = pymunk.Body(body_type=pymunk.Body.STATIC)
    ground_body.position = (0, GROUND_TOP_Y + GROUND_THICKNESS)

    ground_shape = pymunk.Segment(
        ground_body,
        (-GROUND_HALF_WIDTH, 0),
        (GROUND_HALF_WIDTH, 0),
        GROUND_THICKNESS,
    )
    ground_shape.friction = GROUND_FRICTION

    space.add(ground_body, ground_shape)

    return space


def create_world(genome: Genome):
    """Zwraca (stwór, świat) gotowe do symulacji albo do wizualizacji."""
    space = create_space()
    creature = build_creature(genome, START_X, GROUND_TOP_Y)
    creature.add_to_space(space)
    return creature, space


def step_frame(creature, space):
    """Przesuwa symulację o jedną klatkę (1/60 s)."""
    for _ in range(SUBSTEPS):
        creature.update(DT)
        space.step(DT)


def is_exploded(creature):
    for joint in creature.joints:
        position = joint.body.position
        velocity = joint.body.velocity

        if not (
            math.isfinite(position.x) and math.isfinite(position.y)
            and math.isfinite(velocity.x) and math.isfinite(velocity.y)
        ):
            return True
        if velocity.length > MAX_JOINT_SPEED:
            return True
        if position.y < GROUND_TOP_Y - MAX_HEIGHT_ABOVE_GROUND:
            return True
        if position.y > GROUND_TOP_Y + MAX_DEPTH_BELOW_GROUND:
            return True

    return False


def simulate(genome: Genome, seconds=SIMULATION_SECONDS):
    """Symuluje stwora i zwraca przesunięcie środka masy w poziomie (ze znakiem).

    Zwraca None, jeśli symulacja się rozsypała.
    """
    creature, space = create_world(genome)
    start_x, _ = creature.get_center_of_mass()

    for _ in range(round(seconds / FRAME_DT)):
        step_frame(creature, space)

        if is_exploded(creature):
            return None

    end_x, _ = creature.get_center_of_mass()
    return end_x - start_x


def evaluate(genome: Genome, seconds=SIMULATION_SECONDS):
    """Fitness: przesunięcie w prawo (w lewo jest ujemne).

    Rozsypana symulacja dostaje karę gorszą niż jakikolwiek zwykły wynik.
    """
    displacement = simulate(genome, seconds)

    if displacement is None:
        return EXPLODED_FITNESS

    return displacement
