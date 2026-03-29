"""
Live pygame view of one simulated ED day.

Run from this folder:
    python visual.py

Controls:
    +/-     faster / slower simulation clock
    Space   pause / resume
    Esc     quit

Requires: ``pip install pygame-ce`` (or ``pygame``; on Python 3.14+ use pygame-ce if wheels fail).
"""

from __future__ import annotations

import hashlib
import random
import sys

import pygame
import simpy

from config import (
    AVG_PATIENTS_PER_DAY,
    DAY_MINUTES,
    DEFAULT_SIM_SPEED,
    ED_ROOM_COUNT,
    PHYSICIAN_COUNT,
    RANDOM_SEED,
    VISUAL_HEIGHT,
    VISUAL_WIDTH,
)
from ed_simulation import EDSimulation
from icd import icd_causes


def icd_color(code: str) -> tuple[int, int, int]:
    """Stable pastel RGB per ICD code (for room cell fill)."""
    digest = hashlib.md5(code.encode(), usedforsecurity=False).digest()
    return (
        72 + digest[0] % 156,
        72 + digest[1] % 156,
        72 + digest[2] % 156,
    )


def format_sim_clock(minutes: float) -> str:
    total = int(max(0, minutes))
    h, m = divmod(total, 60)
    return f"{h:02d}:{m:02d}"


def run_visual(seed: int | None = RANDOM_SEED, sim_speed: float = DEFAULT_SIM_SPEED) -> None:
    if seed is not None:
        random.seed(seed)

    pygame.init()
    pygame.display.set_caption("Hospital ED simulation")
    screen = pygame.display.set_mode((VISUAL_WIDTH, VISUAL_HEIGHT))
    clock = pygame.time.Clock()

    try:
        font = pygame.font.SysFont("segoeui", 20)
        font_small = pygame.font.SysFont("segoeui", 15)
    except Exception:
        font = pygame.font.Font(None, 22)
        font_small = pygame.font.Font(None, 16)

    env = simpy.Environment()
    model = EDSimulation(
        env=env,
        ed_room_count=ED_ROOM_COUNT,
        physician_count=PHYSICIAN_COUNT,
        avg_patients_per_day=AVG_PATIENTS_PER_DAY,
        icds=icd_causes,
    )
    env.process(model.arrival_generator())

    speed = float(sim_speed)
    paused = False
    running = True

    # Layout: 8 columns x 5 rows = 40 rooms
    cols, rows = 8, 5
    margin_x, margin_y = 24, 100
    cell_w = (VISUAL_WIDTH - 2 * margin_x) // cols
    cell_h = 110
    gap = 6

    while running:
        dt_real = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                    speed *= 1.25
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    speed = max(0.5, speed / 1.25)
                elif event.key == pygame.K_SPACE:
                    paused = not paused

        if not paused and env.now < DAY_MINUTES:
            target = min(float(DAY_MINUTES), float(env.now) + speed * dt_real)
            env.run(until=target)

        screen.fill((28, 32, 42))

        # --- HUD ---
        sim_t = env.now
        pct = 100.0 * sim_t / DAY_MINUTES if DAY_MINUTES else 0.0
        busy_phys = getattr(model.physicians, "count", len(model.physicians.users))

        lines = [
            f"Sim time {format_sim_clock(sim_t)} / 24:00   ({pct:.0f}% of day)",
            f"Arrivals: {model.arrivals}   Waiting: {model.waiting_count}   In rooms: {sum(1 for s in model.room_slots if s)}   Done: {model.completed}",
            f"Physicians busy: {busy_phys}/{PHYSICIAN_COUNT}     Rooms: {ED_ROOM_COUNT}",
            f"Speed {speed:.1f} sim min / real sec   [+/-] speed   [Space] pause   [Esc] quit",
        ]
        if paused:
            lines.append("PAUSED")

        y = 12
        for line in lines:
            surf = font.render(line, True, (235, 238, 245))
            screen.blit(surf, (16, y))
            y += 26

        # Progress bar
        bar_x, bar_y, bar_w, bar_h = 16, 72, VISUAL_WIDTH - 32, 10
        pygame.draw.rect(screen, (55, 60, 75), (bar_x, bar_y, bar_w, bar_h), border_radius=4)
        fill_w = int(bar_w * min(1.0, sim_t / DAY_MINUTES))
        if fill_w > 0:
            pygame.draw.rect(screen, (80, 160, 220), (bar_x, bar_y, fill_w, bar_h), border_radius=4)

        # --- Room grid ---
        title = font.render("Treatment bays (by ICD color)", True, (200, 205, 220))
        screen.blit(title, (margin_x, margin_y - 28))

        for idx in range(ED_ROOM_COUNT):
            r, c = divmod(idx, cols)
            x = margin_x + c * (cell_w + gap)
            y = margin_y + r * (cell_h + gap)
            rect = pygame.Rect(x, y, cell_w, cell_h)

            occ = model.room_slots[idx]
            if occ is None:
                pygame.draw.rect(screen, (48, 52, 64), rect, border_radius=6)
                pygame.draw.rect(screen, (70, 76, 92), rect, 1, border_radius=6)
                t = font_small.render(f"#{idx + 1}", True, (120, 125, 140))
                screen.blit(t, (x + 6, y + 6))
            else:
                col = icd_color(occ["code"])
                pygame.draw.rect(screen, col, rect, border_radius=6)
                pygame.draw.rect(screen, (20, 22, 28), rect, 2, border_radius=6)
                t1 = font_small.render(occ["code"], True, (15, 15, 20))
                t2 = font_small.render(f"id {occ['patient_id']}", True, (25, 25, 30))
                screen.blit(t1, (x + 6, y + 8))
                screen.blit(t2, (x + 6, y + 28))

        # --- Physicians row ---
        phy_y = margin_y + rows * (cell_h + gap) + 20
        phy_label = font.render("Physicians (green=idle, red=busy)", True, (200, 205, 220))
        screen.blit(phy_label, (margin_x, phy_y))

        cx = margin_x
        cy = phy_y + 32
        radius = 18
        for i in range(PHYSICIAN_COUNT):
            busy = i < busy_phys
            color = (220, 90, 90) if busy else (90, 200, 120)
            pygame.draw.circle(screen, color, (cx + radius, cy + radius), radius)
            pygame.draw.circle(screen, (30, 35, 45), (cx + radius, cy + radius), radius, 2)
            cx += 2 * radius + 14

        if sim_t >= DAY_MINUTES:
            banner = font.render("Day complete — close window or press Esc", True, (255, 220, 120))
            screen.blit(banner, (16, VISUAL_HEIGHT - 36))

        pygame.display.flip()

    pygame.quit()


def main() -> None:
    seed = RANDOM_SEED
    if len(sys.argv) > 1:
        try:
            seed = int(sys.argv[1])
        except ValueError:
            print("Usage: python visual.py [random_seed]", file=sys.stderr)
            sys.exit(1)
    run_visual(seed=seed)


if __name__ == "__main__":
    main()
