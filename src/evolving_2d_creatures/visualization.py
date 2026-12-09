import pygame


# Rozmiar okna
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 600

# Kolory
BACKGROUND_COLOR = (245, 245, 245)
GROUND_COLOR = (70, 70, 70)


class Visualization:
    def __init__(self):
        pygame.init()

        self.screen = pygame.display.set_mode(
            (WINDOW_WIDTH, WINDOW_HEIGHT)
        )
        pygame.display.set_caption("Evolving 2D Creatures")

        self.clock = pygame.time.Clock()
        self.running = True

    def draw(self, creature):
        self.screen.fill(BACKGROUND_COLOR)

        pygame.draw.line(
            self.screen,
            GROUND_COLOR,
            (0, 500),
            (WINDOW_WIDTH, 500),
            4
        )

        self.draw_muscles(creature)
        self.draw_joints(creature)

        pygame.display.flip()

    def run(self, creature, space):
        dt = 1 / 60

        frame = 0

        initial_center_x = sum(
            joint.body.position.x for joint in creature.joints
        ) / len(creature.joints)

        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

            # Aktualizacja fizyki
            creature.update(dt)
            space.step(dt)

            frame += 1

            if frame % 60 == 0:
                a = creature.joints[0].body.position
                b = creature.joints[1].body.position

                distance = (b - a).length

                print(
                    f"A: {a}, B: {b}, "
                    f"odległość: {distance:.2f}, "
                    f"długość docelowa: {creature.muscles[0].rest_length:.2f}"
                )

                positions = [
                    joint.body.position
                    for joint in creature.joints
                ]

                center_x = sum(position.x for position in positions) / len(positions)
                center_y = sum(position.y for position in positions) / len(positions)

                print(f"Środek masy: ({center_x:.2f}, {center_y:.2f})")

                displacement = center_x - initial_center_x
                print(f"Przesunięcie od początku: {displacement:.2f}")

            # Tymczasowa diagnostyka – raz na sekundę
            if self.clock.get_time() >= 0:
                pass

            # Rysowanie
            self.draw(creature)

            self.clock.tick(60)

        pygame.quit()
    
    def draw_muscles(self, creature):
        for muscle in creature.muscles:
            point_a = muscle.node_a.body.position
            point_b = muscle.node_b.body.position

            if muscle.is_extending():
                color = (70, 120, 200)  # niebieski
            else:
                color = (220, 100, 80)  # czerwony

            pygame.draw.line(
                self.screen,
                color,
                (int(point_a.x), int(point_a.y)),
                (int(point_b.x), int(point_b.y)),
                5
            )

    def draw_joints(self, creature):
        for joint in creature.joints:
            position = joint.body.position

            pygame.draw.circle(
                self.screen,
                (220, 100, 80),
                (int(position.x), int(position.y)),
                5
            )