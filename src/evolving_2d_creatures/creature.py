import pymunk
import math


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

# Sztywność sprężystości kątowej
ANGULAR_STIFFNESS = 500000.0
ANGULAR_DAMPING = 10000.0


class AngularSpring:
    def __init__(self, joint, neighbor_a, neighbor_b):
        self.joint = joint
        self.neighbor_a = neighbor_a
        self.neighbor_b = neighbor_b

        # Zapamiętujemy początkowy kąt
        self.rest_angle = self.get_angle()

    def get_angle(self):
        center = self.joint.body.position

        vector_a = self.neighbor_a.body.position - center
        vector_b = self.neighbor_b.body.position - center

        cross = (
            vector_a.x * vector_b.y
            - vector_a.y * vector_b.x
        )

        dot = vector_a.dot(vector_b)

        return math.atan2(cross, dot)

    def apply_force(self):
        center = self.joint.body.position

        vector_a = self.neighbor_a.body.position - center
        vector_b = self.neighbor_b.body.position - center

        length_a_squared = vector_a.length_squared
        length_b_squared = vector_b.length_squared

        if length_a_squared == 0 or length_b_squared == 0:
            return

        # Aktualne odchylenie od początkowego kąta
        current_angle = self.get_angle()
        angle_difference = current_angle - self.rest_angle

        # Normalizacja różnicy do zakresu [-pi, pi]
        angle_difference = math.atan2(
            math.sin(angle_difference),
            math.cos(angle_difference)
        )

        # Gradient kąta względem położenia sąsiednich stawów
        gradient_a = pymunk.Vec2d(
            vector_a.y / length_a_squared,
            -vector_a.x / length_a_squared
        )

        gradient_b = pymunk.Vec2d(
            -vector_b.y / length_b_squared,
            vector_b.x / length_b_squared
        )

        # Prędkość zmiany kąta
        relative_velocity_a = (
            self.neighbor_a.body.velocity - self.joint.body.velocity
        )
        relative_velocity_b = (
            self.neighbor_b.body.velocity - self.joint.body.velocity
        )

        angular_velocity = (
            gradient_a.dot(relative_velocity_a)
            + gradient_b.dot(relative_velocity_b)
        )

        # Siła sprężystości i tłumienia
        angular_force = (
            ANGULAR_STIFFNESS * angle_difference
            + ANGULAR_DAMPING * angular_velocity
        )

        force_a = -angular_force * gradient_a
        force_b = -angular_force * gradient_b
        force_center = -(force_a + force_b)

        self.neighbor_a.body.apply_force_at_world_point(
            force_a,
            self.neighbor_a.body.position
        )

        self.neighbor_b.body.apply_force_at_world_point(
            force_b,
            self.neighbor_b.body.position
        )

        self.joint.body.apply_force_at_world_point(
            force_center,
            self.joint.body.position
        )

class Creature:
    def __init__(self):
        self.joints = []
        self.muscles = []
        self.angular_springs = []
        self.angular_springs_created = False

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
        self.create_angular_springs()

        for joint in self.joints:
            joint.add_to_space(space)

    def update(self, dt):
        for muscle in self.muscles:
            muscle.update(dt)
            muscle.apply_force()

        for spring in self.angular_springs:
           spring.apply_force()

    def get_center_of_mass(self):
        total_mass = sum(joint.body.mass for joint in self.joints)

        center_x = sum(
            joint.body.position.x * joint.body.mass
            for joint in self.joints
        ) / total_mass

        center_y = sum(
            joint.body.position.y * joint.body.mass
            for joint in self.joints
        ) / total_mass

        return center_x, center_y

    def create_angular_springs(self):
        if self.angular_springs_created:
            return

        # Dla każdego stawu zapisujemy jego sąsiadów
        neighbors = {}

        for joint in self.joints:
            neighbors[joint] = []

        # Odczytujemy połączenia z mięśni
        for muscle in self.muscles:
            neighbors[muscle.node_a].append(muscle.node_b)
            neighbors[muscle.node_b].append(muscle.node_a)

        # Tworzymy sprężynę dla każdej pary mięśni
        # spotykających się w tym samym stawie
        for joint in self.joints:
            joint_neighbors = neighbors[joint]

            for i in range(len(joint_neighbors)):
                for j in range(i + 1, len(joint_neighbors)):
                    spring = AngularSpring(
                        joint,
                        joint_neighbors[i],
                        joint_neighbors[j]
                    )

                    self.angular_springs.append(spring)

        self.angular_springs_created = True
