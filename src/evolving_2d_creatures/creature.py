import pymunk


# Stałe wspólne dla wszystkich stawów
JOINT_RADIUS = 5
JOINT_MASS = 1

# Typy kolizji
JOINT_COLLISION_TYPE = 1
GROUND_COLLISION_TYPE = 2


class Joint:
    def __init__(self, position, friction):
        self.body = pymunk.Body(
            JOINT_MASS,
            float("inf")
        )

        self.body.position = position

        self.shape = pymunk.Circle(
            self.body,
            JOINT_RADIUS
        )

        self.shape.friction = friction
        self.shape.collision_type = JOINT_COLLISION_TYPE

        # Stawy nie kolidują ze sobą
        self.shape.filter = pymunk.ShapeFilter(
            mask=pymunk.ShapeFilter.ALL_MASKS() ^ 1
        )
    

    def add_to_space(self, space):
        space.add(self.body, self.shape)


class Muscle:
    def __init__(
        self,
        node_a,
        node_b,
        extended_length,
        contracted_length,
        strength,
        extension_time,
        contraction_time,
        phase=0.0
    ):
        self.node_a = node_a
        self.node_b = node_b

        self.extended_length = extended_length
        self.contracted_length = contracted_length
        self.strength = strength

        self.extension_time = extension_time
        self.contraction_time = contraction_time

        self.phase = phase
        self.clock = phase

        self.rest_length = extended_length

    def update(self, dt):
        cycle_time = self.extension_time + self.contraction_time

        self.clock = (self.clock + dt) % cycle_time

        if self.clock < self.extension_time:
            self.rest_length = self.extended_length
        else:
            self.rest_length = self.contracted_length

    def apply_force(self):
        delta = self.node_b.body.position - self.node_a.body.position
        distance = delta.length

        if distance == 0:
            return

        direction = delta.normalized()

        # Prędkość względna stawów wzdłuż osi mięśnia
        relative_velocity = (
            self.node_b.body.velocity - self.node_a.body.velocity
        )
        velocity_along_muscle = relative_velocity.dot(direction)

        # Siła sprężystości
        spring_force = self.strength * (distance - self.rest_length)

        # Siła tłumienia
        damping_coefficient = 2.0
        damping_force = damping_coefficient * velocity_along_muscle

        # Łączna siła
        force_magnitude = spring_force + damping_force
        force = direction * force_magnitude

        self.node_a.body.apply_force_at_world_point(
            force, self.node_a.body.position
        )
        self.node_b.body.apply_force_at_world_point(
            -force, self.node_b.body.position
        )

    def is_extending(self):
        return self.clock < self.extension_time

class Creature:
    def __init__(self):
        self.joints = []
        self.muscles = []

    def add_joint(self, position, friction):
        joint = Joint(position, friction)
        self.joints.append(joint)
        return len(self.joints) - 1

    def add_muscle(
        self,
        node_a,
        node_b,
        extended_length,
        contracted_length,
        strength,
        extension_time,
        contraction_time,
        phase=0.0
    ):
        muscle = Muscle(
            self.joints[node_a],
            self.joints[node_b],
            extended_length,
            contracted_length,
            strength,
            extension_time,
            contraction_time,
            phase
        )

        self.muscles.append(muscle)

    def add_to_space(self, space):
        for joint in self.joints:
            joint.add_to_space(space)

    def update(self, dt):
        for muscle in self.muscles:
            muscle.update(dt)
            muscle.apply_force()
