"""Export a single DAS trace per event as a mono WAV file."""

import math
import re
import subprocess
from datetime import timedelta
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import h5py
import numpy as np
from scipy.io import wavfile
from scipy.signal import hilbert, resample_poly

from .plot_event import extract_window, process_counts, read_events, scan_recordings


def _write_waveform_movie(figure, axes, output: Path, duration: float, start: float, frame_rate: float) -> None:
    from matplotlib.animation import FFMpegWriter, writers

    if not writers.is_available("ffmpeg"):
        raise RuntimeError("ffmpeg was not found. Run 'pixi install' to install it, or set WRITE_MP4 = False.")

    cursor = axes.axvline(start, color="tab:red", linewidth=2)
    figure.canvas.draw()
    figure.set_layout_engine("none")
    try:
        with TemporaryDirectory(prefix="beaver_audio_") as temporary:
            silent_movie = Path(temporary) / "waveform.mp4"
            writer = FFMpegWriter(fps=frame_rate, codec="libx264", extra_args=["-pix_fmt", "yuv420p"])
            with writer.saving(figure, str(silent_movie), dpi=100):
                for frame in range(math.ceil(duration * frame_rate)):
                    position = start + frame / frame_rate
                    cursor.set_xdata([position, position])
                    writer.grab_frame()
            result = subprocess.run(
                [
                    writer.bin_path(),
                    "-y",
                    "-loglevel",
                    "error",
                    "-i",
                    str(silent_movie),
                    "-i",
                    str(output),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-t",
                    f"{duration:.9f}",
                    "-movflags",
                    "+faststart",
                    str(output.with_suffix(".mp4")),
                ],
                capture_output=True,
                text=True,
            )
            if result.returncode:
                raise RuntimeError(f"ffmpeg failed: {result.stderr}")
    finally:
        cursor.remove()
    print(f"Saved waveform movie {output.with_suffix('.mp4')}")


def export_event_audio(
    test_ids: list[str],
    *,
    measurements: list[str],
    time_delta: timedelta,
    noise_seconds: float,
    signal_seconds: float,
    fiber_distance_m: float,
    bandpass_hz: tuple[float, float] | None,
    data_folder: str | Path,
    event_list: str | Path,
    output_dir: str | Path,
    frequency_shift_hz: float = 0,
    save_waveform: bool = False,
    show_waveform: bool = False,
    write_mp4: bool = False,
    frame_rate: float = 30,
) -> None:
    """Write mono WAVs, optionally shifting pitch and plotting the original filtered trace."""
    if not np.isfinite(fiber_distance_m):
        raise ValueError("FIBER_DISTANCE_M must be finite")
    if not np.isfinite(frequency_shift_hz) or not 0 <= frequency_shift_hz < 22050:
        raise ValueError("FREQUENCY_SHIFT_HZ must be finite, non-negative and below 22050 Hz")
    if write_mp4 and (not np.isfinite(frame_rate) or frame_rate <= 0):
        raise ValueError("FRAME_RATE must be finite and positive")
    if noise_seconds < 0 or signal_seconds < 0 or noise_seconds + signal_seconds <= 0:
        raise ValueError("NOISE_SECONDS and SIGNAL_SECONDS must be non-negative with a positive total")
    events = read_events(Path(event_list), test_ids, measurements, noise_seconds, signal_seconds, time_delta)
    recordings = scan_recordings(Path(data_folder))
    output_dir = Path(output_dir)

    for event in events:
        overlapping = [
            recording
            for recording in recordings
            if recording.end > event.start.timestamp() and recording.start < event.end.timestamp()
        ]
        if not overlapping:
            raise ValueError("No recordings cover the requested time")
        dt = overlapping[0].dt
        if not np.isfinite(dt) or dt <= 0 or any(recording.dt != dt for recording in overlapping):
            raise ValueError("Audio requires a consistent, positive sample interval")
        if frequency_shift_hz > 0 and 0.5 / dt + frequency_shift_hz >= 22050:
            raise ValueError("FREQUENCY_SHIFT_HZ plus the recording Nyquist frequency must be below 22050 Hz")
        with h5py.File(overlapping[0].path, "r") as handle:
            distances = handle["cableSpec/sensorDistances"][:]
        if not len(distances) or not np.all(np.isfinite(distances)):
            raise ValueError("Recording must contain finite fiber distances")
        if not distances.min() <= fiber_distance_m <= distances.max():
            raise ValueError(
                f"FIBER_DISTANCE_M {fiber_distance_m:g} is outside the recorded fiber "
                f"({distances.min():g}-{distances.max():g} m)"
            )
        distance = float(distances[np.argmin(np.abs(distances - fiber_distance_m))])
        window = extract_window(recordings, event.start.timestamp(), event.end.timestamp(), (distance, distance))
        if window.counts.shape[1] != 1:
            raise ValueError(f"Fiber distance {distance:g} m does not identify a single trace")
        trace = process_counts(window, bandpass_hz, envelope=False)[:, 0]
        if not np.all(np.isfinite(trace)):
            raise ValueError(f"Non-finite audio samples for {event.test_id}, {event.measurement}")
        ratio = (Fraction(str(dt)) * 44100).limit_denominator(1_000_000)
        audio = resample_poly(trace.astype(np.float64), ratio.numerator, ratio.denominator)
        if frequency_shift_hz > 0:
            times = np.arange(len(audio)) / 44100
            # Translate the analytic signal, avoiding a mirrored lower sideband.
            audio = np.real(hilbert(audio) * np.exp(2j * np.pi * frequency_shift_hz * times))
        peak = float(np.max(np.abs(audio)))
        if peak > 0:
            audio /= peak
        samples = np.rint(audio * 32767).astype(np.int16)
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{event.test_id}_{event.measurement}")
        shift_suffix = f"_shift_{frequency_shift_hz:g}Hz" if frequency_shift_hz else ""
        output = output_dir / f"{name}_fiber_{distance:g}m{shift_suffix}.wav"
        output.parent.mkdir(parents=True, exist_ok=True)
        wavfile.write(output, 44100, samples)
        print(
            f"{event.test_id} | {event.measurement}: {event.start:%H:%M:%S.%f} to "
            f"{event.end:%H:%M:%S.%f} UTC, fiber {distance:g} m "
            f"(requested {fiber_distance_m:g} m, channel {window.channels[0]}), "
            f"frequency shift +{frequency_shift_hz:g} Hz -> {output}"
        )
        if save_waveform or show_waveform or write_mp4:
            import matplotlib.pyplot as plt

            figure, axes = plt.subplots(figsize=(12, 4), layout="constrained")
            relative = window.timestamps - event.time.timestamp()
            duration = len(samples) / 44100
            axes.plot(relative, trace, linewidth=0.7)
            axes.axvline(0, color="k", linestyle="--", linewidth=1, label="Event time")
            filtered = "" if bandpass_hz is None else f" | bandpass {bandpass_hz[0]:g}-{bandpass_hz[1]:g} Hz"
            axes.set(
                xlabel="Time relative to event (s)",
                ylabel="Counts",
                xlim=(relative[0], relative[0] + duration),
                title=(
                    f"{event.test_id} | {event.measurement} | {event.time:%Y-%m-%d %H:%M:%S} UTC\n"
                    f"Fiber {distance:g} m, channel {window.channels[0]}{filtered} | before audio frequency shift"
                ),
            )
            axes.legend()
            axes.grid(True, alpha=0.25)
            if frequency_shift_hz:
                axes.text(
                    0.99, 0.98, f"Audio: +{frequency_shift_hz:g} Hz", transform=axes.transAxes, ha="right", va="top"
                )
            try:
                if save_waveform:
                    waveform_output = output.with_suffix(".png")
                    figure.savefig(waveform_output, dpi=160)
                    print(f"Saved waveform {waveform_output}")
                if write_mp4:
                    _write_waveform_movie(figure, axes, output, duration, float(relative[0]), frame_rate)
                if show_waveform:
                    plt.show()
            finally:
                plt.close(figure)
