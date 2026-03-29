"""
Simulation-wide knobs: time horizon, ED capacity, demand, and RNG seed.

All durations are in **minutes** unless noted. `DAY_MINUTES` defines one simulated day.
"""

# One calendar day in simulation time units (minutes).
DAY_MINUTES = 24 * 60

# How many separate daily runs to execute and aggregate in `main`.
DAYS_TO_SIMULATE = 10

# ED treatment spaces (beds/rooms) — shared resource; patients wait until one is free.
ED_ROOM_COUNT = 40

# Attending physicians available to see patients — second bottleneck with rooms.
PHYSICIAN_COUNT = 6

# Average daily volume; used with exponential interarrivals (Poisson arrivals over the day).
AVG_PATIENTS_PER_DAY = 140.0

# Base seed; each day uses `RANDOM_SEED + day_index` so days differ but stay reproducible.
RANDOM_SEED = 42

# --- Pygame view (`visual.py`) ---
# Simulated minutes advanced per real-time second (higher = faster on-screen clock).
DEFAULT_SIM_SPEED = 45.0

VISUAL_WIDTH = 960
VISUAL_HEIGHT = 680
