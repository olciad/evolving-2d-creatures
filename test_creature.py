import pymunk
from evolving_2d_creatures.creature import Creature

# Tworzymy świat fizyczny
space = pymunk.Space()
space.gravity = (0, 900)

# Tworzymy stworzenie
creature = Creature()

# Dodajemy dwa stawy
joint_a = creature.add_joint((200, 200), friction=0.8)
joint_b = creature.add_joint((300, 200), friction=0.8)

# Łączymy je mięśniem
creature.add_muscle(
    node_a=joint_a,
    node_b=joint_b,
    extended_length=100,
    contracted_length=50,
    strength=1,
    extension_time=1.0,
    contraction_time=1.0
)

# Dodajemy stworzenie do świata fizycznego
creature.add_to_space(space)

# Symulacja
dt = 1 / 60

for step in range(600):
    creature.update(dt)
    space.step(dt)

    if step % 60 == 0:
        a = creature.joints[0].body.position
        b = creature.joints[1].body.position

        distance = (b - a).length
        print(f"Czas: {step / 60:.1f}s, odległość: {distance:.2f}")

print("Pozycja stawu A:", creature.joints[0].body.position)
print("Pozycja stawu B:", creature.joints[1].body.position)