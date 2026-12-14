# BeaverFiber

BeaverFiber visualizes Fiber-Optic DAS (Distributed Acoustic Sensing) recordings. New here? Start with [STUDENT_START_HERE.md](STUDENT_START_HERE.md). This readme is the full reference.

| Tool | Command | What it does | Output |
|------|---------|--------------|--------|
| **beaver_event.py** | `pixi run beaver-event` | Waterfall plot + noise/signal power spectrum per test | PNG + SEG-Y |
| **beaver_audio.py** | `pixi run beaver-audio` | Single-trace audio and synchronized waveform movie per test | WAV + optional PNG/MP4 |
| **beaver_playback.py** | `pixi run beaver-playback` | Plays recordings as a scrolling waterfall animation | On screen |
| **beaver_movie.py** | `pixi run beaver-movie` | Map movie of amplitude along the fiber over time | MP4 + GeoPackage (QGIS) |

## Quick Start

### 1. Install

[Install Pixi](https://pixi.sh), then in this folder run:

```powershell
pixi install
```

### 2. Configure your data

Copy the example settings file:

```powershell
Copy-Item .env_example .env
```

Edit `.env` and point each campaign to its folder with HDF5 recordings:

```dotenv
data_folder_ijken = "C:/path/to/recordings/ijken"
data_folder_droog = "C:/path/to/recordings/droog"
data_folder_vochtig = "C:/path/to/recordings/vochtig"
data_folder_nat = "C:/path/to/recordings/nat"
```

Each script picks one campaign with `DATA_FOLDER = env_path("data_folder_<campaign>")` at the top. Pick the event list of the same campaign (`EVENT_LIST`).

### 3. Run a tool

Open one of the four scripts, adjust the `EDIT THESE SETTINGS` block at the top, then run:

```powershell
pixi run beaver-event     # Plot waterfall + power spectrum
pixi run beaver-audio     # Export single-trace audio
pixi run beaver-playback  # Play as animated waterfall
pixi run beaver-movie     # Create QGIS layer + MP4 video
```

## Repository Layout

```
BeaverFiber/
├── README.md                 Full reference (this file)
├── STUDENT_START_HERE.md     5-minute intro
├── beaver_event.py           Tool: plot waterfall + PSD
├── beaver_audio.py           Tool: export single-trace WAV audio
├── beaver_playback.py        Tool: animate waterfall
├── beaver_movie.py           Tool: map movie + QGIS layer
├── .env_example              Copy to .env and set the data_folder_<campaign> paths
├── pyproject.toml            Dependencies, pixi tasks, pytest and ruff settings
├── event_lists/              Event lists (CSV) per campaign
├── channel_fiber_map/        Channel-to-map coordinates (GeoPackage)
├── outputs/                  Generated plots, SEG-Y, audio and videos (not in git)
├── src/beaverfiber/          Python library used by the tools
├── tests/                    Automated tests (pytest)
├── COPYING, COPYING.LESSER   License (LGPL-3.0)
└── CITATION.cff              How to cite this software
```

## Common Settings (all tools)

| Setting | Meaning | Example |
|---------|---------|---------|
| `DATA_FOLDER` | Campaign recordings, read from `.env` | `env_path("data_folder_nat")` |
| `TEST_IDS` | Which tests to process | `["TST-001", "TST-002"]` |
| `MEASUREMENTS` | Measurement columns from the CSV, with the exact header text | `["1e stap, houten pootjes"]` |
| `TIME_DELTA` | Clock offset: UTC = event-list time − `TIME_DELTA` | `timedelta(hours=1)` |
| `FIBER_RANGE_M` | Fiber section to show (metres) | `(20, 1262)` or `None` for all |
| `BANDPASS_HZ` | Frequency filter range | `(10, 30)` or `None` for none |
| `NORMALIZE_CHANNELS` | Equalize colors between channels | `False` |
| `CLIP_QUANTILE` | Color contrast: lower = more contrast, `1.0` = full range | `0.99` |

`TEST_IDS`, `MEASUREMENTS` and `TIME_DELTA` are used by `beaver_event.py`, `beaver_audio.py` and `beaver_movie.py`; `beaver_playback.py` uses a start/stop time instead. The audio tool uses `FIBER_DISTANCE_M` instead of `FIBER_RANGE_M` and has no color or channel-normalization settings.

## Tool-Specific Settings

### beaver_event.py

```python
EVENT_LIST = ... / "event_lists" / "beaver_fiber_event_list_nat.csv"
FIBER_MAP = ... / "channel_fiber_map" / "channel_mapped_fiber.gpkg"  # RD X/Y in SEG-Y
NOISE_SECONDS = 10  # Pre-event window (seconds)
SIGNAL_SECONDS = 10  # Post-event window (seconds)
ENVELOPE = False  # Use Hilbert amplitude envelope
INTERPOLATION = "kaiser"  # Waterfall smoothing
SHOW_PLOTS = False  # Open plots in a window
WRITE_SEGY = True  # Save as SEG-Y file
```

**Output:** `outputs/<data folder name>/<test>_<measurement>_waterfall_psd.png` and `.sgy`

#### SEG-Y layout

SEG-Y revision 1, big-endian IEEE float32, one trace per channel. Trace time zero is the first sample of the window. Amplitudes are the processed counts, after the bandpass and envelope steps but without normalization or clipping.

| Trace header bytes | Content |
|--------------------|---------|
| 13–16 | HDF5 channel ID |
| 37–40 (offset) | Fiber distance in whole millimetres, unscaled |
| 71–72 | Coordinate scalar `-1000`: divide X/Y by 1000 to get metres |
| 73–76 / 77–80 | Source X/Y: RD New position of the channel |
| 81–84 / 85–88 | Receiver (group) X/Y: same RD New position |
| 181–184 / 185–188 | CDP X/Y: same RD New position |
| 89–90 | Coordinate units `1` (metres) |
| 157–168 | Start time (UTC) of the first sample |

The RD positions come from `channel_fiber_map/channel_mapped_fiber.gpkg` (set with `FIBER_MAP`), the same source `beaver_movie.py` uses. Channels without an RD position get X/Y = 0; the textual header lists them.

To quickly inspect a SEG-Y file (traces, textual and trace headers), open it in [Geo2View](https://geo2x.com/geo2view.html).

### beaver_audio.py

Select events exactly as in `beaver_event.py`: `DATA_FOLDER`, `EVENT_LIST`, `TEST_IDS`,
`MEASUREMENTS`, `TIME_DELTA`, `NOISE_SECONDS` and `SIGNAL_SECONDS`.
Each file includes the complete pre-event and post-event window.

```python
FIBER_DISTANCE_M = 100  # Select the nearest recorded channel (no spatial averaging)
BANDPASS_HZ = (10, 30)  # Same zero-phase filter as beaver_event.py; None to disable
FREQUENCY_SHIFT_HZ = 200  # 10-30 Hz becomes 210-230 Hz; 0 keeps the original pitch
SAVE_WAVEFORM = True  # Save a waveform PNG alongside each WAV
SHOW_WAVEFORM = False  # Also open an interactive waveform plot
WRITE_MP4 = True  # Waveform video with synchronized audio and a moving red playhead
FRAME_RATE = 30
```

Distances outside the recorded fiber are rejected. The actual selected distance and
channel are printed; the distance is also included in the filename.

**Output:** `outputs/<data folder name>/<test>_<measurement>_fiber_<distance>m.wav`

Files are mono, 16-bit PCM at 44.1 kHz, resampled from the recording rate without
changing duration. The optional additive frequency shift makes low frequencies audible
without speeding up events; it changes frequency ratios, unlike a pitch multiplier.
Shifted filenames end in `_shift_<shift>Hz.wav`, keeping them separate from unshifted
exports. Shifts that could alias the recording's frequency range are rejected.
Each file is peak-normalized independently for listening,
so loudness is not comparable between files. Silence stays silent. There is no
envelope, quantile clipping, or SEG-Y export.

The optional waveform PNG has the same stem as the WAV. It shows the original
bandpass-filtered counts **before** normalization or frequency shifting, with time
relative to the event, an event-time marker, and the actual fiber distance/channel.
`SHOW_WAVEFORM` displays this plot even if `SAVE_WAVEFORM` is disabled.

`WRITE_MP4` saves a movie alongside the WAV (same stem, `.mp4`). It shows the full
original filtered waveform with a red vertical playhead synchronized to the exported
audio, including any frequency shift. The black dashed line marks the event time;
the horizontal axis remains seconds relative to that event. `FRAME_RATE` controls
playhead smoothness, not audio speed. MP4 export uses ffmpeg from the pixi environment
and works independently of the PNG and interactive-plot options.

### beaver_playback.py

```python
START_DATETIME = "2026-10-12 11:01:00"
STOP_DATETIME = "2026-10-12 11:06:00"
TIMEZONE = "Europe/Amsterdam"
INTERPOLATION = "kaiser"  # Waterfall smoothing
DISPLAY_SECONDS = 10  # Time window shown at once
PLAYBACK_SPEED = 4.0  # 4.0 = 4 recorded seconds per real second
FPS = 60  # Screen refresh rate
MAX_TIME_ROWS = 1000  # Lower = faster but coarser
PREFETCH_BLOCKS = 4  # Data blocks read ahead
```

**Usage:** press Space to pause/resume, close the window to stop.

### beaver_movie.py

```python
EVENT_LIST = ROOT / "event_lists" / "beaver_fiber_event_list_nat.csv"
NOISE_SECONDS = 2  # Time before the event
SIGNAL_SECONDS = 20  # Time after the event
ENVELOPE = True  # Use Hilbert amplitude envelope
SLICE_INTERVAL_S = 0.02  # Time between frames
UPSAMPLE_FACTOR = 8  # Map points per channel spacing
WRITE_GEOPACKAGE = True  # Create QGIS layer
WRITE_MP4 = True  # Create MP4 video
FRAME_RATE = 10  # MP4 fps
BASEMAP = "Esri.WorldImagery"  # Background (None for offline)
WATERFALL_INSET = True  # Show waterfall animation beside the map
MAP_EXTENT_RD = None  # Zoom region (RD coordinates) or None for full fiber
LINE_WIDTH = 4  # Fiber line width on the map
```

**Output:**

- `outputs/<data folder name>/<test>_<measurement>_time_slices.gpkg` (open in QGIS for temporal playback)
- `outputs/<data folder name>/<test>_<measurement>_time_slices.mp4` (video)

## Event Lists

Ready-made event lists are in `event_lists/`:

| File | Campaign |
|------|----------|
| `beaver_fiber_event_list_ijken.csv` | Calibration (ijken) |
| `beaver_fiber_event_list_droog.csv` | Dry (droog) |
| `beaver_fiber_event_list_vochtig.csv` | Moist (vochtig) |
| `beaver_fiber_event_list_nat.csv` | Wet (nat) |

Select one with `EVENT_LIST` in `beaver_event.py`, `beaver_audio.py` or `beaver_movie.py`.

### Format

```csv
Test-ID,Date,1e stap,2e stap
TST-001,12-10-2026,11:06:15,11:06:45
TST-002,12-10-2026,11:08:20,11:08:50
```

| Column | Format | Example |
|--------|--------|---------|
| `Test-ID` | Unique identifier | `TST-001` |
| `Date` | `DD-MM-YYYY` or `YYYY-MM-DD` | `12-10-2026` |
| Measurement columns | Any header name; times as `HH:MM:SS` | `11:06:15` |

Supported encodings: UTF-8, UTF-8 with BOM, Windows-1252.

## Fiber Map

`channel_fiber_map/channel_mapped_fiber.gpkg` maps HDF5 channels to their geographic positions (RD New). `beaver_movie.py` uses it for the map, and `beaver_event.py` uses it for the SEG-Y X/Y coordinates. `schematic_fiber_cable.png` shows the cable layout.

## Troubleshooting

| Problem | Solution |
|---------|----------|
| **Missing data_folder_... in .env** | Add that `data_folder_<campaign>` line to `.env` (see `.env_example`) |
| **No valid time for ...** | The measurement time in the CSV is empty for that test |
| **Recordings do not cover ...** | The requested time range is not in your HDF5 files; check dates, times and `TIME_DELTA` |
| **Skipping unreadable ...** | That HDF5 file may be damaged |
| **Module not found** | Run `pixi install` again |
| **No data visible / plot looks flat** | Lower `CLIP_QUANTILE` (e.g. `0.95`) or change `BANDPASS_HZ` |
| **Movie is too large or slow** | Increase `SLICE_INTERVAL_S` (e.g. `0.05`) or narrow `FIBER_RANGE_M` |

---

Your recordings are only read; they are never modified.

## Development

Tests and linting run in a separate `dev` pixi environment, so the default install stays small:

```powershell
pixi run -e dev test          # pytest
pixi run -e dev lint          # ruff check
pixi run -e dev format        # ruff format
pixi run -e dev format-check  # ruff format --check
```

GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) runs the lint, format check and tests on Windows and Linux for every push and pull request.

Text files use LF line endings on all platforms (set in `.gitattributes`); Git and ruff keep it that way.

## License

BeaverFiber is licensed under the GNU Lesser General Public License v3.0 ([COPYING.LESSER](COPYING.LESSER), which builds on [COPYING](COPYING)). To cite it, see [CITATION.cff](CITATION.cff).
