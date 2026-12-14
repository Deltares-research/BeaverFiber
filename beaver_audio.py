"""Save one audio trace per test. Edit the settings below, then run: pixi run beaver-audio"""

from datetime import timedelta
from pathlib import Path

from beaverfiber import export_event_audio
from beaverfiber.plot_event import env_path

# ============================================================================
# EDIT THESE SETTINGS
# ============================================================================

DATA_FOLDER = env_path("data_folder_nat")  # data_folder_ijken, _droog, _vochtig or _nat in .env
EVENT_LIST = Path(__file__).resolve().parent / "event_lists" / "beaver_fiber_event_list_nat.csv"
OUTPUT_DIR = Path(__file__).parent / "outputs" / DATA_FOLDER.name

TEST_IDS = ["TST-007d"]
MEASUREMENTS = ["1e stap, houten pootjes"]

TIME_DELTA = timedelta(hours=1)  # UTC = event-list time - TIME_DELTA
NOISE_SECONDS = 2
SIGNAL_SECONDS = 12

FIBER_DISTANCE_M = 560  # Nearest recorded channel; must be within the recorded fiber
BANDPASS_HZ = (10, 30)  # None to disable
FREQUENCY_SHIFT_HZ = 200  # Add to all frequencies without changing duration; 0 for original audio
SAVE_WAVEFORM = True  # Save a PNG of the filtered trace before the audio frequency shift
SHOW_WAVEFORM = False  # Also display the waveform interactively
WRITE_MP4 = True  # Waveform movie with the exported audio and a moving playhead
FRAME_RATE = 30


export_event_audio(
    TEST_IDS,
    measurements=MEASUREMENTS,
    time_delta=TIME_DELTA,
    noise_seconds=NOISE_SECONDS,
    signal_seconds=SIGNAL_SECONDS,
    fiber_distance_m=FIBER_DISTANCE_M,
    bandpass_hz=BANDPASS_HZ,
    data_folder=DATA_FOLDER,
    event_list=EVENT_LIST,
    output_dir=OUTPUT_DIR,
    frequency_shift_hz=FREQUENCY_SHIFT_HZ,
    save_waveform=SAVE_WAVEFORM,
    show_waveform=SHOW_WAVEFORM,
    write_mp4=WRITE_MP4,
    frame_rate=FRAME_RATE,
)
