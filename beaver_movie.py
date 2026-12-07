"""Map movie of DAS amplitudes along the fiber (QGIS GeoPackage + MP4).

Edit the settings below, then run: pixi run beaver-movie
"""

from datetime import timedelta
from pathlib import Path

from beaverfiber import make_event_movies
from beaverfiber.plot_event import env_path

ROOT = Path(__file__).resolve().parent
DATA_FOLDER = env_path("data_folder_nat")  # data_folder_ijken, _droog, _vochtig or _nat in .env
EVENT_LIST = ROOT / "event_lists" / "beaver_fiber_event_list_nat.csv"
FIBER_MAP = ROOT / "channel_fiber_map" / "channel_mapped_fiber.gpkg"
OUTPUT_DIR = ROOT / "outputs" / DATA_FOLDER.name

# ============================================================================
# EDIT THESE SETTINGS
# ============================================================================

TEST_IDS = [
    "TST-001",
    "TST-002",
    "TST-003",
    "TST-004",
    "TST-007-a",
    "TST-007-b",
    "TST-008",
    "TST-009",
    "TST-012",
    "TST-013",
    "TST-001d",
    "TST-002d",
    "TST-003d",
    "TST-004d",
    "TST-007d",
    "TST-009d",
    "TST-013d",
]

MEASUREMENTS = [
    "1e stap, houten pootjes",
    "2e stap, houten pootjes intensief",
    "3e stap, hark",
    "4e stap, hark intensief",
    "5e stap, houten pootjes intensief / dieper dan zode",
    "6e stap, graven met de handen ( met handschoenen)",
]

TIME_DELTA = timedelta(hours=1)

NOISE_SECONDS = 2
SIGNAL_SECONDS = 12

FIBER_RANGE_M = (20, 1262)
BANDPASS_HZ = (10, 40)
ENVELOPE = True
NORMALIZE_CHANNELS = False
CLIP_QUANTILE = 0.99

SLICE_INTERVAL_S = 0.02
UPSAMPLE_FACTOR = 8

WRITE_GEOPACKAGE = False
WRITE_MP4 = True
FRAME_RATE = 10
BASEMAP = "Esri.WorldImagery"
WATERFALL_INSET = True
MAP_EXTENT_RD = None
LINE_WIDTH = 4


make_event_movies(
    TEST_IDS,
    measurements=MEASUREMENTS,
    time_delta=TIME_DELTA,
    noise_seconds=NOISE_SECONDS,
    signal_seconds=SIGNAL_SECONDS,
    fiber_range_m=FIBER_RANGE_M,
    normalize_channels=NORMALIZE_CHANNELS,
    bandpass_hz=BANDPASS_HZ,
    envelope=ENVELOPE,
    clip_quantile=CLIP_QUANTILE,
    slice_interval_s=SLICE_INTERVAL_S,
    upsample_factor=UPSAMPLE_FACTOR,
    data_folder=DATA_FOLDER,
    event_list=EVENT_LIST,
    fiber_map=FIBER_MAP,
    output_dir=OUTPUT_DIR,
    write_geopackage=WRITE_GEOPACKAGE,
    write_mp4=WRITE_MP4,
    frame_rate=FRAME_RATE,
    basemap=BASEMAP,
    waterfall_inset=WATERFALL_INSET,
    map_extent_rd=MAP_EXTENT_RD,
    line_width=LINE_WIDTH,
)
