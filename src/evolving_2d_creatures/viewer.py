"""Podgląd zapisanego stwora w oknie, w tych samych warunkach co ocena.

Kamera jedzie za stworem, bo dobre osobniki szybko wychodzą poza okno.
"""

import pygame

from evolving_2d_creatures.fitness import (
    FRAME_DT,
    GROUND_TOP_Y,
    SIMULATION_SECONDS,
    create_world,
    step_frame,
)
from evolving_2d_creatures.genome import Genome
from evolving_2d_creatures.visualization import (
    BACKGROUND_COLOR,
    GROUND_COLOR,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    Visualization,
)


MARKER_SPACING = 100
MARKER_COLOR = (170, 170, 170)
TEXT_COLOR = (40, 40, 40)
EXTENDING_COLOR = (70, 120, 200)
CONTRACTING_COLOR = (220, 100, 80)


class FollowingVisualization(Visualization):
    def __init__(self):
        super().__init__()
        self.font = pygame.font.SysFont(None, 24)

    def draw_world(self, creature, start_x, seconds):
        center_x, _ = creature.get_center_of_mass()
        offset = WINDOW_WIDTH / 2 - center_x

        self.screen.fill(BACKGROUND_COLOR)

        # Podłoże i znaczniki co 100 px, żeby było widać ruch
        pygame.draw.rect(
            self.screen,
            GROUND_COLOR,
            (0, GROUND_TOP_Y, WINDOW_WIDTH, WINDOW_HEIGHT - GROUND_TOP_Y),
        )

        first = int((center_x - WINDOW_WIDTH / 2) // MARKER_SPACING) * MARKER_SPACING
        for world_x in range(first, first + WINDOW_WIDTH + MARKER_SPACING, MARKER_SPACING):
            screen_x = int(world_x + offset)
            pygame.draw.line(
                self.screen,
                MARKER_COLOR,
                (screen_x, GROUND_TOP_Y - 15),
                (screen_x, GROUND_TOP_Y),
                2,
            )
            label = self.font.render(str(int(world_x - start_x)), True, MARKER_COLOR)
            self.screen.blit(label, (screen_x + 4, GROUND_TOP_Y - 32))

        for muscle in creature.muscles:
            a = muscle.node_a.body.position
            b = muscle.node_b.body.position
            color = EXTENDING_COLOR if muscle.is_extending() else CONTRACTING_COLOR
            pygame.draw.line(
                self.screen,
                color,
                (int(a.x + offset), int(a.y)),
                (int(b.x + offset), int(b.y)),
                5,
            )

        for joint in creature.joints:
            position = joint.body.position
            pygame.draw.circle(
                self.screen,
                CONTRACTING_COLOR,
                (int(position.x + offset), int(position.y)),
                5,
            )

        text = self.font.render(
            f"czas: {seconds:5.1f} s   dystans: {center_x - start_x:8.1f}",
            True,
            TEXT_COLOR,
        )
        self.screen.blit(text, (15, 15))

        pygame.display.flip()


def view(genome: Genome, seconds=SIMULATION_SECONDS):
    """Pokazuje symulację. Po upływie czasu oceny zatrzymuje się na ostatniej klatce."""
    creature, space = create_world(genome)
    start_x, _ = creature.get_center_of_mass()

    visualization = FollowingVisualization()
    frames = round(seconds / FRAME_DT)
    frame = 0

    while visualization.running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                visualization.running = False

        if frame < frames:
            step_frame(creature, space)
            frame += 1

        visualization.draw_world(creature, start_x, frame * FRAME_DT)
        visualization.clock.tick(60)

    pygame.quit()
