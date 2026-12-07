"""Play the recordings as a scrolling waterfall movie. Edit the settings below, then run: pixi run waterfall-stream"""

from beaverfiber import stream_waterfall
from beaverfiber.plot_event import env_path

# ============================================================================
# EDIT THESE SETTINGS
# ============================================================================

DATA_FOLDER = env_path("data_folder_ijken")  # data_folder_ijken, _droog, _vochtig or _nat in .env
START_DATETIME = "2026-10-12 11:01:00"
STOP_DATETIME = "2026-10-12 11:06:00"
TIMEZONE = "Europe/Amsterdam"

FIBER_RANGE_M = (20, 1250)
NORMALIZE_CHANNELS = False
BANDPASS_HZ = None
INTERPOLATION = "kaiser"
CLIP_QUANTILE = 0.8

DISPLAY_SECONDS = 10
PLAYBACK_SPEED = 4.0
FPS = 60
MAX_TIME_ROWS = 1000
PREFETCH_BLOCKS = 4

stream_waterfall(
    START_DATETIME,
    STOP_DATETIME,
    timezone_name=TIMEZONE,
    fiber_range_m=FIBER_RANGE_M,
    normalize_channels=NORMALIZE_CHANNELS,
    bandpass_hz=BANDPASS_HZ,
    interpolation=INTERPOLATION,
    clip_quantile=CLIP_QUANTILE,
    display_seconds=DISPLAY_SECONDS,
    playback_speed=PLAYBACK_SPEED,
    fps=FPS,
    max_time_rows=MAX_TIME_ROWS,
    prefetch_blocks=PREFETCH_BLOCKS,
    data_folder=DATA_FOLDER,
)
