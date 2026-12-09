import pymunk

from evolving_2d_creatures.creature import Creature
from evolving_2d_creatures.visualization import Visualization


# Świat fizyczny
space = pymunk.Space()
space.gravity = (0, 900)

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


# Stworzenie
creature = Creature()

joint_a = creature.add_joint((450, 400), friction=0.0)
joint_b = creature.add_joint((550, 400), friction=0.0)

creature.add_muscle(
    node_a=joint_a,
    node_b=joint_b,
    extended_length=100,
    contracted_length=50,
    strength=1,
    extension_time=1.0,
    contraction_time=1.0
)

creature.add_to_space(space)


# Wizualizacja
visualization = Visualization()
visualization.run(creature, space)