"""Mapowanie genotyp -> fenotyp: z grafu powstaje stwór w pymunk."""

from evolving_2d_creatures.creature import JOINT_RADIUS, Creature
from evolving_2d_creatures.genome import Genome


def build_creature(genome: Genome, start_x, ground_top_y):
    """Buduje stwora tak, żeby stał na podłożu, ze środkiem w start_x.

    Każdy stwór startuje z tego samego miejsca: najniższy staw dotyka podłoża,
    a środek ciała w poziomie wypada w start_x. Układ lokalny genotypu ma oś y
    w górę, pymunk w dół, stąd odwrócenie.
    """
    creature = Creature()

    center_x = sum(joint.x for joint in genome.joints) / len(genome.joints)
    lowest_y = min(joint.y for joint in genome.joints)

    for joint in genome.joints:
        position = (
            start_x + (joint.x - center_x),
            ground_top_y - JOINT_RADIUS - (joint.y - lowest_y),
        )
        creature.add_joint(position, friction=joint.friction)

    for muscle in genome.muscles:
        length = genome.distance(muscle.a, muscle.b)
        extended_length = length * muscle.extended_ratio
        contracted_length = min(
            length * muscle.contracted_ratio,
            extended_length,
        )
        cycle_time = muscle.extension_time + muscle.contraction_time

        creature.add_muscle(
            node_a=muscle.a,
            node_b=muscle.b,
            extended_length=extended_length,
            contracted_length=contracted_length,
            strength=muscle.strength,
            extension_time=muscle.extension_time,
            contraction_time=muscle.contraction_time,
            phase=muscle.phase * cycle_time,
        )

    return creature
