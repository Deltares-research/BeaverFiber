import math
import subprocess
from datetime import UTC, datetime, timedelta

import h5py
import numpy as np
import pytest
from scipy.io import wavfile

from beaverfiber import export_event_audio
from beaverfiber.plot_event import bandpass


@pytest.fixture
def audio_input(tmp_path):
    folder = tmp_path / "recordings"
    folder.mkdir()
    start = datetime(2026, 10, 28, 12, tzinfo=UTC).timestamp()
    # Two files straddle the event; only the middle channel has the target tones.
    for index in range(2):
        times = index + np.arange(400) / 400
        trace = np.sin(2 * np.pi * 20 * times) + np.sin(2 * np.pi * 100 * times)
        with h5py.File(folder / f"{index}.hdf5", "w") as handle:
            handle["header/time"] = start + index
            handle["header/dt"] = 1 / 400
            handle["header/channels"] = [5, 6, 7]
            handle["cableSpec/sensorDistances"] = [10.0, 12.5, 15.0]
            handle["data"] = np.column_stack([np.zeros(400), trace, np.ones(400)])
    event_list = tmp_path / "events.csv"
    event_list.write_text(
        'Test-ID,Date,"1e stap, houten pootjes",other\n'
        "TST-001,28-10-2026,13:00:01,13:00:01\n"
        "TST-002,28-10-2026,13:00:01,13:00:01\n"
    )
    return {
        "test_ids": ["TST-001", "TST-002"],
        "measurements": ["1e stap, houten pootjes", "other"],
        "time_delta": timedelta(hours=1),
        "noise_seconds": 0.5,
        "signal_seconds": 0.75,
        "fiber_distance_m": 12,
        "bandpass_hz": None,
        "data_folder": folder,
        "event_list": event_list,
        "output_dir": tmp_path / "audio",
    }


@pytest.mark.parametrize("filtered", [False, True])
def test_audio_selects_one_trace_and_preserves_timing_and_pitch(audio_input, filtered):
    if filtered:
        audio_input["bandpass_hz"] = (10, 30)
    export_event_audio(**audio_input)
    outputs = sorted(audio_input["output_dir"].glob("*.wav"))
    assert len(outputs) == 4
    assert all(path.name.endswith("_fiber_12.5m.wav") for path in outputs)
    rate, samples = wavfile.read(outputs[0])
    assert rate == 44100
    assert samples.dtype == np.int16
    assert samples.ndim == 1
    assert len(samples) == round(1.25 * rate)
    assert np.max(np.abs(samples.astype(float))) == 32767
    # Exclude filter/resampler edges when measuring the two source tones.
    times = np.arange(len(samples)) / rate
    middle = (times > 0.2) & (times < 1.05)
    amplitudes = [
        abs(np.sum(samples[middle] * np.exp(-2j * np.pi * frequency * times[middle]))) for frequency in (20, 100)
    ]
    assert amplitudes[0] > 1e6
    if filtered:
        assert amplitudes[1] < amplitudes[0] * 0.02
    else:
        assert 0.9 < amplitudes[1] / amplitudes[0] < 1.1
        # The window starts halfway through the first file, not at the event.
        expected = np.sin(2 * np.pi * 20 * (0.5 + times)) + np.sin(2 * np.pi * 100 * (0.5 + times))
        assert np.corrcoef(samples[middle], expected[middle])[0, 1] > 0.999


def test_silent_channel_exports_silence(audio_input):
    audio_input["fiber_distance_m"] = 10
    export_event_audio(**audio_input)
    for output in audio_input["output_dir"].glob("*.wav"):
        _, samples = wavfile.read(output)
        assert not np.any(samples)


@pytest.mark.parametrize("distance", [9, 16, float("nan")])
def test_invalid_fiber_distance_is_rejected(audio_input, distance):
    audio_input["fiber_distance_m"] = distance
    with pytest.raises(ValueError, match="FIBER_DISTANCE_M"):
        export_event_audio(**audio_input)


def test_incomplete_recordings_are_rejected(audio_input):
    audio_input["signal_seconds"] = 2
    with pytest.raises(ValueError, match="complete requested time"):
        export_event_audio(**audio_input)


@pytest.mark.parametrize("filtered", [False, True])
def test_frequency_shift_preserves_duration_and_translates_tones(audio_input, filtered):
    audio_input["frequency_shift_hz"] = 200
    if filtered:
        audio_input["bandpass_hz"] = (10, 30)
    export_event_audio(**audio_input)
    outputs = sorted(audio_input["output_dir"].glob("*.wav"))
    assert len(outputs) == 4
    assert all(path.name.endswith("_fiber_12.5m_shift_200Hz.wav") for path in outputs)
    rate, samples = wavfile.read(outputs[0])
    assert len(samples) == round(1.25 * rate)
    times = np.arange(len(samples)) / rate
    middle = (times > 0.2) & (times < 1.05)
    amplitudes = {
        frequency: abs(np.sum(samples[middle] * np.exp(-2j * np.pi * frequency * times[middle])))
        for frequency in (20, 100, 180, 220, 300)
    }
    assert amplitudes[220] > 1e6
    for frequency in (20, 100, 180):
        assert amplitudes[frequency] < amplitudes[220] * 0.02
    if filtered:
        assert amplitudes[300] < amplitudes[220] * 0.02
    else:
        assert 0.9 < amplitudes[300] / amplitudes[220] < 1.1


def test_frequency_shift_keeps_silence_silent(audio_input):
    audio_input.update(fiber_distance_m=10, frequency_shift_hz=200)
    export_event_audio(**audio_input)
    for output in audio_input["output_dir"].glob("*.wav"):
        _, samples = wavfile.read(output)
        assert not np.any(samples)


@pytest.mark.parametrize("shift", [-1, float("nan"), float("inf"), 22050, 21900])
def test_invalid_frequency_shift_is_rejected(audio_input, shift):
    audio_input["frequency_shift_hz"] = shift
    with pytest.raises(ValueError, match="FREQUENCY_SHIFT_HZ"):
        export_event_audio(**audio_input)
    assert not audio_input["output_dir"].exists()


@pytest.mark.parametrize(("save", "show"), [(True, False), (False, True)])
def test_waveform_shows_original_filtered_trace_and_event_time(audio_input, monkeypatch, save, show):
    import matplotlib.pyplot as plt
    from matplotlib.figure import Figure

    figures = []
    shown = []
    original_close = plt.close

    def close(figure=None):
        if isinstance(figure, Figure):
            figures.append(figure)
        original_close(figure)

    monkeypatch.setattr(plt, "close", close)
    monkeypatch.setattr(plt, "show", lambda: shown.append(plt.gcf()))
    audio_input.update(
        frequency_shift_hz=200,
        bandpass_hz=(10, 30),
        save_waveform=save,
        show_waveform=show,
    )
    export_event_audio(**audio_input)
    assert len(figures) == 4
    assert len(shown) == (4 if show else 0)
    outputs = sorted(audio_input["output_dir"].glob("*.png"))
    assert len(outputs) == (4 if save else 0)
    for output in outputs:
        assert output.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    axes = figures[0].axes[0]
    trace, marker = axes.lines
    times = 0.5 + np.arange(500) / 400
    expected = bandpass((np.sin(2 * np.pi * 20 * times) + np.sin(2 * np.pi * 100 * times))[:, None], 1 / 400, (10, 30))[
        :, 0
    ]
    np.testing.assert_allclose(trace.get_xdata(), times - 1, atol=1e-6)
    np.testing.assert_allclose(trace.get_ydata(), expected, atol=1e-10)
    np.testing.assert_array_equal(marker.get_xdata(), [0, 0])
    assert "Fiber 12.5 m, channel 6" in axes.get_title()
    assert "bandpass 10-30 Hz" in axes.get_title()


@pytest.mark.parametrize("frame_rate", [0, -1, float("nan")])
def test_invalid_movie_frame_rate_is_rejected(audio_input, frame_rate):
    audio_input.update(write_mp4=True, frame_rate=frame_rate)
    with pytest.raises(ValueError, match="FRAME_RATE"):
        export_event_audio(**audio_input)


def test_waveform_movie_has_synchronized_playhead_and_shifted_audio(audio_input, monkeypatch):
    from matplotlib.animation import FFMpegWriter, writers

    from beaverfiber import audio as audio_module

    if not writers.is_available("ffmpeg"):
        pytest.skip("ffmpeg is required for waveform movie integration")

    original_write = audio_module._write_waveform_movie
    geometry = {}

    def write_movie(figure, axes, output, duration, start, frame_rate):
        original_write(figure, axes, output, duration, start, frame_rate)
        geometry["size"] = figure.canvas.get_width_height()
        geometry["positions"] = [
            axes.get_xaxis_transform().transform((start + frame / frame_rate, 0.5))[0] for frame in (0, 4)
        ]

    monkeypatch.setattr(audio_module, "_write_waveform_movie", write_movie)
    audio_input.update(
        test_ids=["TST-001"],
        measurements=["other"],
        bandpass_hz=(10, 30),
        frequency_shift_hz=200,
        write_mp4=True,
        frame_rate=6,
    )
    export_event_audio(**audio_input)
    (movie,) = audio_input["output_dir"].glob("*.mp4")
    assert not list(audio_input["output_dir"].glob("*.png"))
    assert movie.stem.endswith("_shift_200Hz")
    ffmpeg = FFMpegWriter.bin_path()
    decoded_video = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(movie), "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True,
        check=True,
        timeout=60,
    )
    width, height = geometry["size"]
    frames = np.frombuffer(decoded_video.stdout, dtype=np.uint8).reshape(-1, height, width, 3)
    assert len(frames) == math.ceil(1.25 * 6)
    for frame_index, position in zip((0, 4), geometry["positions"], strict=True):
        frame = frames[frame_index]
        red = (frame[:, :, 0] > 140) & (frame[:, :, 1] < 110) & (frame[:, :, 2] < 110)
        cursor_x = np.argmax(red.sum(axis=0))
        assert abs(cursor_x - position) < 4
    decoded_audio = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(movie), "-vn", "-f", "f32le", "-ac", "1", "-ar", "44100", "-"],
        capture_output=True,
        check=True,
        timeout=60,
    )
    samples = np.frombuffer(decoded_audio.stdout, dtype="<f4")
    assert round(1.25 * 44100) <= len(samples) <= round(1.25 * 44100) + 1024
    times = np.arange(len(samples)) / 44100
    middle = (times > 0.2) & (times < 1.05)
    amplitudes = {
        frequency: abs(np.sum(samples[middle] * np.exp(-2j * np.pi * frequency * times[middle])))
        for frequency in (20, 220, 300)
    }
    assert amplitudes[220] > 1000
    assert amplitudes[20] < amplitudes[220] * 0.03
    assert amplitudes[300] < amplitudes[220] * 0.03
