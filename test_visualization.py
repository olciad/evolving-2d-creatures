import pymunk
import math

from evolving_2d_creatures.creature import Creature
from evolving_2d_creatures.visualization import Visualization


def add_muscle(creature, joint_a, joint_b, phase):
    position_a = creature.joints[joint_a].body.position
    position_b = creature.joints[joint_b].body.position

    length = (position_b - position_a).length

    creature.add_muscle(
        node_a=joint_a,
        node_b=joint_b,
        extended_length=length,
        contracted_length=length * 0.65,
        strength=40,
        extension_time=1.0,
        contraction_time=1.0,
        phase=phase
    )


def create_square():
    creature = Creature()

    positions = [
        (450, 400),
        (550, 400),
        (550, 300),
        (450, 300)
    ]

    for position in positions:
        creature.add_joint(position, friction=0.5)

    add_muscle(creature, 0, 1, 0.0)
    add_muscle(creature, 1, 2, 0.5)
    add_muscle(creature, 2, 3, 1.0)
    add_muscle(creature, 3, 0, 1.5)

    return creature


def create_pentagon():
    creature = Creature()

    positions = [
        (500, 270),
        (576, 325),
        (547, 414),
        (453, 414),
        (424, 325)
    ]

    for position in positions:
        creature.add_joint(position, friction=0.5)

    for i in range(5):
        add_muscle(creature, i, (i + 1) % 5, i * 0.4)

    return creature


def create_chain():
    creature = Creature()

    positions = [
        (400, 400),
        (500, 300),
        (600, 400)
    ]

    for position in positions:
        creature.add_joint(position, friction=0.5)

    add_muscle(creature, 0, 1, 0.0)
    add_muscle(creature, 1, 2, 1.0)

    return creature

# Świat fizyczny
space = pymunk.Space()
space.iterations = 30
space.gravity = (0, 400)

# Podłoże
ground_body = pymunk.Body(body_type=pymunk.Body.STATIC)
ground_body.position = (0, 500)

ground_shape = pymunk.Segment(
    ground_body,
    (-1000, 0),
    (2000, 0),
    5
)
ground_shape.friction = 0.8

space.add(ground_body, ground_shape)


# Wybór stworzenia
TEST_CREATURE = "pentagon"

if TEST_CREATURE == "square":
    creature = create_square()

elif TEST_CREATURE == "pentagon":
    creature = create_pentagon()

elif TEST_CREATURE == "chain":
    creature = create_chain()

creature.add_to_space(space)


# Wizualizacja
visualization = Visualization()
visualization.run(creature, space)