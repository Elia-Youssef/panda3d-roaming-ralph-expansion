"""Shared constants for the Roaming Ralph overworld framework.

One place for window, player, camera, and UI tuning so the other modules read as
configuration rather than magic numbers. No Panda3D imports here on purpose: this
stays a plain data module that every other module can import safely.
"""

# --- Window ---
APP_TITLE = "Roaming Ralph - Overworld Framework"
WINDOW_SIZE = (1280, 720)
SKY_COLOR = (0.53, 0.80, 0.92, 1.0)

# --- Player ---
PLAYER_NAME = "Ralph"
PLAYER_SCALE = 0.2
PLAYER_SPAWN_LIFT = 1.5          # raise above the start_point so the ground ray can settle
MOVE_SPEED = 18.0                # ground-plane units per second
TURN_RATE_DEG = 720.0           # how fast Ralph rotates to face his travel direction

# --- Third-person orbit camera ---
CAM_DISTANCE = 16.0
CAM_START_HEADING = 180.0        # behind the spawn facing
CAM_START_PITCH = 14.0           # degrees, camera slightly above the player
CAM_PITCH_MIN = -5.0
CAM_PITCH_MAX = 55.0
CAM_MOUSE_SENSITIVITY = 0.18
CAM_MIN_HEIGHT_ABOVE_GROUND = 1.5

# --- UI palette ---
PANEL_BG = (0.0, 0.0, 0.0, 0.55)
TEXT_LIGHT = (1.0, 1.0, 1.0, 1.0)
TEXT_DIM = (0.82, 0.88, 0.95, 1.0)
ACCENT = (1.0, 0.84, 0.22, 1.0)
PROMPT_BG = (0.04, 0.05, 0.10, 0.72)
