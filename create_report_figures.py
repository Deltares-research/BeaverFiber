"""Create custom comparison figures for the report.

Figure 1: TST-007d_1e stap channels 241-328, side-by-side without and with bandpass filter
Figure 2: TST-007d comparing 1e and 4e stap with bandpass filter

Run with: pixi run -e dev python create_report_figures.py
"""

from datetime import timedelta
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
from beaverfiber.plot_event import (
    extract_window,
    env_path,
    normalize,
    process_counts,
    read_events,
    scan_recordings,
    color_limit,
    Event,
    mean_psd,
    waterfall_image,
)

# ============================================================================
# SETTINGS
# ============================================================================

DATA_FOLDER = env_path("data_folder_nat")
EVENT_LIST = Path(__file__).resolve().parent / "event_lists" / "beaver_fiber_event_list_nat.csv"
OUTPUT_DIR = Path(__file__).parent / "outputs" / "report_figures"

TEST_ID = "TST-007d"
MEASUREMENTS = [
    "1e stap, houten pootjes",
    "4e stap, hark intensief",
]

CHANNEL_RANGE = (492, 669)  # channels to display
FIBER_START_M = 60  # Starting fiber distance for second set of figures
TIME_DELTA = timedelta(hours=1)
NOISE_SECONDS = 2
SIGNAL_SECONDS = 12

NOISE_SECONDS_SHORT = 1
SIGNAL_SECONDS_SHORT = 3

BANDPASS_HZ = (8, 100)
INTERPOLATION = "kaiser"
CLIP_QUANTILE = 0.8
SHOW_PLOTS = False


# ============================================================================
# HELPER FUNCTION
# ============================================================================


def extract_channel_range(recordings, event_start, event_end, channel_start, channel_end):
    """Extract window for specific channel range."""
    # Get full window first
    window = extract_window(
        recordings,
        event_start.timestamp(),
        event_end.timestamp(),
        fiber_range_m=None,
    )
    
    # Find indices for the requested channel range
    channel_indices = np.where((window.channels >= channel_start) & (window.channels <= channel_end))[0]
    
    if len(channel_indices) == 0:
        raise ValueError(f"No channels found in range {channel_start}-{channel_end}")
    
    # Extract subset
    subset_channels = window.channels[channel_indices]
    subset_distances = window.distances[channel_indices]
    subset_counts = window.counts[:, channel_indices]
    
    # Create modified window object with subset data
    from beaverfiber.plot_event import Window
    return Window(
        counts=subset_counts,
        timestamps=window.timestamps,
        channels=subset_channels,
        distances=subset_distances,
        dt=window.dt,
    )


# ============================================================================
# FIGURE 1: 1e stap without and with bandpass (side-by-side)
# ============================================================================


def create_figure_1_comparison(events, recordings, output_dir):
    """Create side-by-side comparison of same data with/without bandpass."""
    # Get 1e stap event
    event_1e = events[0]  # 1e stap
    
    # Extract window for channel range
    window = extract_channel_range(
        recordings,
        event_1e.start,
        event_1e.end,
        CHANNEL_RANGE[0],
        CHANNEL_RANGE[1],
    )
    
    # Create figure with two very tall, narrow subplots
    fig, axes = plt.subplots(
        1, 2,
        figsize=(10, 12),
    )
    
    # Add general title for the figure
    fig.suptitle(f"{TEST_ID} - 1e stap", fontsize=16, y=0.99)
    fig.subplots_adjust(top=0.93, wspace=0.35)
    
    # Process both datasets first
    counts_no_filter = window.counts
    display_no_filter = counts_no_filter  # No normalization
    
    counts_filtered = process_counts(window, BANDPASS_HZ, envelope=False)
    display_filtered = counts_filtered  # No normalization
    
    # Calculate limits based on percentile clipping
    limit_no_filter = color_limit(display_no_filter, CLIP_QUANTILE)
    limit_filtered = color_limit(display_filtered, CLIP_QUANTILE)
    limit = max(limit_no_filter, limit_filtered)
    
    times = [
        mdates.date2num(event_1e.start),
        mdates.date2num(event_1e.end),
    ]
    
    # Left: without bandpass
    im_left = waterfall_image(
        axes[0],
        window.distances,
        display_no_filter,
        times,
        INTERPOLATION,
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
    )
    axes[0].invert_yaxis()
    axes[0].yaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    
    # Mark the event time
    axes[0].axhline(
        mdates.date2num(event_1e.time),
        color="k",
        linestyle="--",
        linewidth=1.5,
        label="Start graverij",
    )
    axes[0].set_xlabel("fiberafstand(m)", fontsize=16)
    axes[0].set_ylabel("Tijd (UTC)", fontsize=16)
    axes[0].set_title(
        "No bandpass filter",
        fontsize=14,
    )
    axes[0].legend(loc="upper right", fontsize=12)
    
    # Right: with bandpass
    im_right = waterfall_image(
        axes[1],
        window.distances,
        display_filtered,
        times,
        INTERPOLATION,
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
    )
    axes[1].invert_yaxis()
    axes[1].yaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    
    # Mark the event time
    axes[1].axhline(
        mdates.date2num(event_1e.time),
        color="k",
        linestyle="--",
        linewidth=2,
        label="Start graverij",
    )
    axes[1].set_xlabel("fiberafstand(m)", fontsize=16)
    axes[1].set_ylabel("")
    axes[1].set_title(
        f"Bandpass {BANDPASS_HZ[0]}-{BANDPASS_HZ[1]} Hz",
        fontsize=14,
    )
    axes[1].legend(loc="upper right", fontsize=12)
    
    # Single colorbar on the right
    cbar = fig.colorbar(im_right, ax=axes, label="Amplitude", extend="both", pad=0.08, fraction=0.046)
    cbar.ax.tick_params(labelsize=12)
    cbar.set_label("Amplitude", fontsize=14)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{TEST_ID}_1e_stap_bandpass_comparison.png"
    fig.savefig(output_file, dpi=150, bbox_inches="tight")
    print(f"✓ Saved: {output_file}")
    if SHOW_PLOTS:
        plt.show()
    plt.close(fig)


# ============================================================================
# FIGURE 2: 1e stap vs 4e stap with bandpass (side-by-side)
# ============================================================================


def create_figure_2_comparison(events, recordings, output_dir):
    """Create side-by-side comparison of 1e and 4e stap with bandpass."""
    # Get events
    event_1e = events[0]  # 1e stap
    event_4e = events[1]  # 4e stap
    
    # Extract windows for both measurements
    window_1e = extract_channel_range(
        recordings,
        event_1e.start,
        event_1e.end,
        CHANNEL_RANGE[0],
        CHANNEL_RANGE[1],
    )
    
    window_4e = extract_channel_range(
        recordings,
        event_4e.start,
        event_4e.end,
        CHANNEL_RANGE[0],
        CHANNEL_RANGE[1],
    )
    
    # Create figure with two very tall, narrow subplots
    fig, axes = plt.subplots(
        1, 2,
        figsize=(10, 12),
    )
    
    # Add general title for the figure
    fig.suptitle(f"{TEST_ID} - Bandpass {BANDPASS_HZ[0]}-{BANDPASS_HZ[1]} Hz", fontsize=16, y=0.99)
    fig.subplots_adjust(top=0.93, wspace=0.35)
    
    # Process both datasets first
    counts_1e = process_counts(window_1e, BANDPASS_HZ, envelope=False)
    display_1e = counts_1e  # No normalization
    
    counts_4e = process_counts(window_4e, BANDPASS_HZ, envelope=False)
    display_4e = counts_4e  # No normalization
    
    # Calculate limits based on percentile clipping
    limit_1e = color_limit(display_1e, CLIP_QUANTILE)
    limit_4e = color_limit(display_4e, CLIP_QUANTILE)
    limit = max(limit_1e, limit_4e)
    
    times_1e = [
        mdates.date2num(event_1e.start),
        mdates.date2num(event_1e.end),
    ]
    
    times_4e = [
        mdates.date2num(event_4e.start),
        mdates.date2num(event_4e.end),
    ]
    
    # Left: 1e stap with bandpass
    im_left = waterfall_image(
        axes[0],
        window_1e.distances,
        display_1e,
        times_1e,
        INTERPOLATION,
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
    )
    axes[0].invert_yaxis()
    axes[0].yaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    
    # Mark the event time
    axes[0].axhline(
        mdates.date2num(event_1e.time),
        color="k",
        linestyle="--",
        linewidth=2,
        label="Start graverij",
    )
    axes[0].set_xlabel("fiberafstand(m)", fontsize=16)
    axes[0].set_ylabel("Tijd (UTC)", fontsize=16)
    axes[0].set_title(
        "1e stap",
        fontsize=14,
    )
    axes[0].legend(loc="upper right", fontsize=12)
    
    # Right: 4e stap with bandpass
    im_right = waterfall_image(
        axes[1],
        window_4e.distances,
        display_4e,
        times_4e,
        INTERPOLATION,
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
    )
    axes[1].invert_yaxis()
    axes[1].yaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    
    # Mark the event time
    axes[1].axhline(
        mdates.date2num(event_4e.time),
        color="k",
        linestyle="--",
        linewidth=2,
        label="Start graverij",
    )
    axes[1].set_xlabel("fiberafstand(m)", fontsize=16)
    axes[1].set_ylabel("")
    axes[1].set_title(
        "4e stap",
        fontsize=14,
    )
    axes[1].legend(loc="upper right", fontsize=12)
    
    # Single colorbar on the right
    cbar = fig.colorbar(im_right, ax=axes, label="Amplitude", extend="both", pad=0.08, fraction=0.046)
    cbar.ax.tick_params(labelsize=12)
    cbar.set_label("Amplitude", fontsize=14)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{TEST_ID}_1e_vs_4e_stap_bandpass.png"
    fig.savefig(output_file, dpi=150, bbox_inches="tight")
    print(f"✓ Saved: {output_file}")
    if SHOW_PLOTS:
        plt.show()
    plt.close(fig)


# ============================================================================
# FIGURE 3: 1e stap without and with bandpass (vertically stacked, short interval)
# ============================================================================


def create_figure_3_short_interval(events, recordings, output_dir):
    """Create vertically stacked comparison of same data with different filters.
    
    Uses 3 seconds of signal only and full fiber from 60m.
    Shows: no filter, bandpass 8-100 Hz, bandpass 8-30 Hz.
    """
    # Get 1e stap event
    event_1e = events[0]  # 1e stap
    
    # Extract window for full fiber from 60m onwards - signal only (3 seconds)
    window = extract_window(
        recordings,
        event_1e.time.timestamp(),
        (event_1e.time + timedelta(seconds=SIGNAL_SECONDS_SHORT)).timestamp(),
        fiber_range_m=None,
    )
    
    # Filter to fiber distance >= 60m
    fiber_indices = np.where(window.distances >= FIBER_START_M)[0]
    if len(fiber_indices) == 0:
        raise ValueError(f"No channels found at fiber distance >= {FIBER_START_M}m")
    
    subset_channels = window.channels[fiber_indices]
    subset_distances = window.distances[fiber_indices]
    subset_counts = window.counts[:, fiber_indices]
    
    from beaverfiber.plot_event import Window
    window_filtered = Window(
        counts=subset_counts,
        timestamps=window.timestamps,
        channels=subset_channels,
        distances=subset_distances,
        dt=window.dt,
    )
    
    # Create figure with three vertically stacked, wide subplots
    fig, axes = plt.subplots(
        3, 1,
        figsize=(14, 12),
    )
    
    # Add general title for the figure
    fig.suptitle(f"{TEST_ID} - 1e stap (Signal only)", fontsize=16, y=0.99)
    fig.subplots_adjust(top=0.93, hspace=0.4)
    
    # Process datasets
    counts_no_filter = window_filtered.counts
    display_no_filter = counts_no_filter  # No normalization
    
    counts_filtered_100 = process_counts(window_filtered, BANDPASS_HZ, envelope=False)
    display_filtered_100 = counts_filtered_100  # No normalization
    
    counts_filtered_30 = process_counts(window_filtered, (8, 30), envelope=False)
    display_filtered_30 = counts_filtered_30  # No normalization
    
    # Calculate limits based on percentile clipping
    limit_no_filter = color_limit(display_no_filter, CLIP_QUANTILE)
    limit_100 = color_limit(display_filtered_100, CLIP_QUANTILE)
    limit_30 = color_limit(display_filtered_30, CLIP_QUANTILE)
    limit = max(limit_no_filter, limit_100, limit_30)
    
    times = [
        mdates.date2num(event_1e.time),
        mdates.date2num(event_1e.time + timedelta(seconds=SIGNAL_SECONDS_SHORT)),
    ]
    
    # Top: without bandpass
    im_top = waterfall_image(
        axes[0],
        window_filtered.distances,
        display_no_filter,
        times,
        INTERPOLATION,
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
    )
    axes[0].invert_yaxis()
    axes[0].yaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    axes[0].set_xlim(FIBER_START_M, window_filtered.distances.max())
    axes[0].set_xlabel("fiberafstand(m)", fontsize=16)
    axes[0].set_ylabel("Tijd (UTC)", fontsize=16)
    axes[0].set_title(
        "No bandpass filter",
        fontsize=14,
    )
    
    # Middle: bandpass 8-100 Hz
    im_middle = waterfall_image(
        axes[1],
        window_filtered.distances,
        display_filtered_100,
        times,
        INTERPOLATION,
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
    )
    axes[1].invert_yaxis()
    axes[1].yaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    axes[1].set_xlim(FIBER_START_M, window_filtered.distances.max())
    axes[1].set_xlabel("fiberafstand(m)", fontsize=16)
    axes[1].set_ylabel("Tijd (UTC)", fontsize=16)
    axes[1].set_title(
        "Bandpass 8-100 Hz",
        fontsize=14,
    )
    
    # Bottom: bandpass 8-30 Hz
    im_bottom = waterfall_image(
        axes[2],
        window_filtered.distances,
        display_filtered_30,
        times,
        INTERPOLATION,
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
    )
    axes[2].invert_yaxis()
    axes[2].yaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    axes[2].set_xlim(FIBER_START_M, window_filtered.distances.max())
    axes[2].set_xlabel("fiberafstand(m)", fontsize=16)
    axes[2].set_ylabel("Tijd (UTC)", fontsize=16)
    axes[2].set_title(
        "Bandpass 8-30 Hz",
        fontsize=14,
    )
    
    # Single colorbar on the right
    cbar = fig.colorbar(im_bottom, ax=axes, label="Amplitude", extend="both", pad=0.08, fraction=0.046)
    cbar.ax.tick_params(labelsize=12)
    cbar.set_label("Amplitude", fontsize=14)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{TEST_ID}_1e_stap_short_bandpass_comparison.png"
    fig.savefig(output_file, dpi=150, bbox_inches="tight")
    print(f"✓ Saved: {output_file}")
    if SHOW_PLOTS:
        plt.show()
    plt.close(fig)


# ============================================================================
# FIGURE 4: 1e stap vs 4e stap with bandpass (vertically stacked, short interval)
# ============================================================================


def create_figure_4_short_interval(events, recordings, output_dir):
    """Create vertically stacked comparison of 1e and 4e stap with 8-100 Hz bandpass.
    
    Uses 3 seconds of signal only and full fiber from 60m.
    """
    # Get events
    event_1e = events[0]  # 1e stap
    event_4e = events[1]  # 4e stap
    
    # Extract windows for both measurements - signal only (3 seconds) from 60m onwards
    window_1e_full = extract_window(
        recordings,
        event_1e.time.timestamp(),
        (event_1e.time + timedelta(seconds=SIGNAL_SECONDS_SHORT)).timestamp(),
        fiber_range_m=None,
    )
    
    window_4e_full = extract_window(
        recordings,
        event_4e.time.timestamp(),
        (event_4e.time + timedelta(seconds=SIGNAL_SECONDS_SHORT)).timestamp(),
        fiber_range_m=None,
    )
    
    # Filter both to fiber distance >= 60m
    fiber_indices_1e = np.where(window_1e_full.distances >= FIBER_START_M)[0]
    fiber_indices_4e = np.where(window_4e_full.distances >= FIBER_START_M)[0]
    
    if len(fiber_indices_1e) == 0 or len(fiber_indices_4e) == 0:
        raise ValueError(f"No channels found at fiber distance >= {FIBER_START_M}m")
    
    from beaverfiber.plot_event import Window
    
    window_1e = Window(
        counts=window_1e_full.counts[:, fiber_indices_1e],
        timestamps=window_1e_full.timestamps,
        channels=window_1e_full.channels[fiber_indices_1e],
        distances=window_1e_full.distances[fiber_indices_1e],
        dt=window_1e_full.dt,
    )
    
    window_4e = Window(
        counts=window_4e_full.counts[:, fiber_indices_4e],
        timestamps=window_4e_full.timestamps,
        channels=window_4e_full.channels[fiber_indices_4e],
        distances=window_4e_full.distances[fiber_indices_4e],
        dt=window_4e_full.dt,
    )
    
    # Create figure with two vertically stacked, wide subplots
    fig, axes = plt.subplots(
        2, 1,
        figsize=(14, 10),
    )
    
    # Add general title for the figure
    fig.suptitle(f"{TEST_ID} - 1e vs 4e stap - Bandpass 8-100 Hz (Signal only)", fontsize=16, y=0.99)
    fig.subplots_adjust(top=0.93, hspace=0.4)
    
    # Process datasets with 8-100 Hz bandpass
    counts_1e = process_counts(window_1e, BANDPASS_HZ, envelope=False)
    display_1e = counts_1e
    
    counts_4e = process_counts(window_4e, BANDPASS_HZ, envelope=False)
    display_4e = counts_4e
    
    # Calculate limits based on percentile clipping
    limit_1e = color_limit(display_1e, CLIP_QUANTILE)
    limit_4e = color_limit(display_4e, CLIP_QUANTILE)
    limit = max(limit_1e, limit_4e)
    
    times_1e = [
        mdates.date2num(event_1e.time),
        mdates.date2num(event_1e.time + timedelta(seconds=SIGNAL_SECONDS_SHORT)),
    ]
    
    times_4e = [
        mdates.date2num(event_4e.time),
        mdates.date2num(event_4e.time + timedelta(seconds=SIGNAL_SECONDS_SHORT)),
    ]
    
    # Top: 1e stap
    im_top = waterfall_image(
        axes[0],
        window_1e.distances,
        display_1e,
        times_1e,
        INTERPOLATION,
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
    )
    axes[0].invert_yaxis()
    axes[0].yaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    axes[0].set_xlim(FIBER_START_M, window_1e.distances.max())
    axes[0].set_xlabel("fiberafstand(m)", fontsize=16)
    axes[0].set_ylabel("Tijd (UTC)", fontsize=16)
    axes[0].set_title(
        "1e stap",
        fontsize=14,
    )
    
    # Bottom: 4e stap
    im_bottom = waterfall_image(
        axes[1],
        window_4e.distances,
        display_4e,
        times_4e,
        INTERPOLATION,
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
    )
    axes[1].invert_yaxis()
    axes[1].yaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    axes[1].set_xlim(FIBER_START_M, window_4e.distances.max())
    axes[1].set_xlabel("fiberafstand(m)", fontsize=16)
    axes[1].set_ylabel("Tijd (UTC)", fontsize=16)
    axes[1].set_title(
        "4e stap",
        fontsize=14,
    )
    
    # Single colorbar on the right
    cbar = fig.colorbar(im_bottom, ax=axes, label="Amplitude", extend="both", pad=0.08, fraction=0.046)
    cbar.ax.tick_params(labelsize=12)
    cbar.set_label("Amplitude", fontsize=14)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{TEST_ID}_1e_vs_4e_stap_short_bandpass.png"
    fig.savefig(output_file, dpi=150, bbox_inches="tight")
    print(f"✓ Saved: {output_file}")
    if SHOW_PLOTS:
        plt.show()
    plt.close(fig)


# ============================================================================
# FIGURE 5: 1e stap vs 4e stap with 8-30 Hz bandpass (vertically stacked, short interval)
# ============================================================================


def create_figure_5_short_interval(events, recordings, output_dir):
    """Create vertically stacked comparison of 1e and 4e stap with 8-30 Hz bandpass.
    
    Uses 3 seconds of signal only and full fiber from 60m.
    """
    # Get events
    event_1e = events[0]  # 1e stap
    event_4e = events[1]  # 4e stap
    
    # Extract windows for both measurements - signal only (3 seconds) from 60m onwards
    window_1e_full = extract_window(
        recordings,
        event_1e.time.timestamp(),
        (event_1e.time + timedelta(seconds=SIGNAL_SECONDS_SHORT)).timestamp(),
        fiber_range_m=None,
    )
    
    window_4e_full = extract_window(
        recordings,
        event_4e.time.timestamp(),
        (event_4e.time + timedelta(seconds=SIGNAL_SECONDS_SHORT)).timestamp(),
        fiber_range_m=None,
    )
    
    # Filter both to fiber distance >= 60m
    fiber_indices_1e = np.where(window_1e_full.distances >= FIBER_START_M)[0]
    fiber_indices_4e = np.where(window_4e_full.distances >= FIBER_START_M)[0]
    
    if len(fiber_indices_1e) == 0 or len(fiber_indices_4e) == 0:
        raise ValueError(f"No channels found at fiber distance >= {FIBER_START_M}m")
    
    from beaverfiber.plot_event import Window
    
    window_1e = Window(
        counts=window_1e_full.counts[:, fiber_indices_1e],
        timestamps=window_1e_full.timestamps,
        channels=window_1e_full.channels[fiber_indices_1e],
        distances=window_1e_full.distances[fiber_indices_1e],
        dt=window_1e_full.dt,
    )
    
    window_4e = Window(
        counts=window_4e_full.counts[:, fiber_indices_4e],
        timestamps=window_4e_full.timestamps,
        channels=window_4e_full.channels[fiber_indices_4e],
        distances=window_4e_full.distances[fiber_indices_4e],
        dt=window_4e_full.dt,
    )
    
    # Create figure with two vertically stacked, wide subplots
    fig, axes = plt.subplots(
        2, 1,
        figsize=(14, 10),
    )
    
    # Add general title for the figure
    fig.suptitle(f"{TEST_ID} - 1e vs 4e stap - Bandpass 8-30 Hz (Signal only)", fontsize=16, y=0.99)
    fig.subplots_adjust(top=0.93, hspace=0.4)
    
    # Process datasets with 8-30 Hz bandpass
    counts_1e = process_counts(window_1e, (8, 30), envelope=False)
    display_1e = counts_1e
    
    counts_4e = process_counts(window_4e, (8, 30), envelope=False)
    display_4e = counts_4e
    
    # Calculate limits based on percentile clipping
    limit_1e = color_limit(display_1e, CLIP_QUANTILE)
    limit_4e = color_limit(display_4e, CLIP_QUANTILE)
    limit = max(limit_1e, limit_4e)
    
    times_1e = [
        mdates.date2num(event_1e.time),
        mdates.date2num(event_1e.time + timedelta(seconds=SIGNAL_SECONDS_SHORT)),
    ]
    
    times_4e = [
        mdates.date2num(event_4e.time),
        mdates.date2num(event_4e.time + timedelta(seconds=SIGNAL_SECONDS_SHORT)),
    ]
    
    # Top: 1e stap
    im_top = waterfall_image(
        axes[0],
        window_1e.distances,
        display_1e,
        times_1e,
        INTERPOLATION,
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
    )
    axes[0].invert_yaxis()
    axes[0].yaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    axes[0].set_xlim(FIBER_START_M, window_1e.distances.max())
    axes[0].set_xlabel("fiberafstand(m)", fontsize=16)
    axes[0].set_ylabel("Tijd (UTC)", fontsize=16)
    axes[0].set_title(
        "1e stap",
        fontsize=14,
    )
    
    # Bottom: 4e stap
    im_bottom = waterfall_image(
        axes[1],
        window_4e.distances,
        display_4e,
        times_4e,
        INTERPOLATION,
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
    )
    axes[1].invert_yaxis()
    axes[1].yaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    axes[1].set_xlim(FIBER_START_M, window_4e.distances.max())
    axes[1].set_xlabel("fiberafstand(m)", fontsize=16)
    axes[1].set_ylabel("Tijd (UTC)", fontsize=16)
    axes[1].set_title(
        "4e stap",
        fontsize=14,
    )
    
    # Single colorbar on the right
    cbar = fig.colorbar(im_bottom, ax=axes, label="Amplitude", extend="both", pad=0.08, fraction=0.046)
    cbar.ax.tick_params(labelsize=12)
    cbar.set_label("Amplitude", fontsize=14)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{TEST_ID}_1e_vs_4e_stap_short_bandpass_8-30hz.png"
    fig.savefig(output_file, dpi=150, bbox_inches="tight")
    print(f"✓ Saved: {output_file}")
    if SHOW_PLOTS:
        plt.show()
    plt.close(fig)


# ============================================================================
# MAIN
# ============================================================================


if __name__ == "__main__":
    import matplotlib
    if not SHOW_PLOTS:
        matplotlib.use("Agg")
    
    print("Reading events and recordings...")
    events = read_events(
        Path(EVENT_LIST),
        [TEST_ID],
        MEASUREMENTS,
        NOISE_SECONDS,
        SIGNAL_SECONDS,
        TIME_DELTA,
    )
    recordings = scan_recordings(Path(DATA_FOLDER))
    
    print("\nCreating Figure 1 (1e stap: with/without bandpass)...")
    create_figure_1_comparison(events, recordings, OUTPUT_DIR)
    
    print("\nCreating Figure 2 (1e vs 4e stap: with bandpass)...")
    create_figure_2_comparison(events, recordings, OUTPUT_DIR)
    
    print("\nCreating Figure 3 (1e stap short interval: 3 filters)...")
    create_figure_3_short_interval(events, recordings, OUTPUT_DIR)
    
    print("\nCreating Figure 4 (1e vs 4e stap short interval: 8-100 Hz)...")
    create_figure_4_short_interval(events, recordings, OUTPUT_DIR)
    
    print("\nCreating Figure 5 (1e vs 4e stap short interval: 8-30 Hz)...")
    create_figure_5_short_interval(events, recordings, OUTPUT_DIR)
    
    print("\n✓ All figures created successfully!")
