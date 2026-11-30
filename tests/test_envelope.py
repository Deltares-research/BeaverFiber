from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import matplotlib.pyplot as plt
import numpy as np
import pytest
from scipy.signal import hilbert

from beaverfiber import plot_event


@pytest.mark.parametrize("envelope", [True, False])
@pytest.mark.parametrize("bandpass_hz", [(5, 15), None])
def test_processed_samples_reach_waterfall_psd_and_segy(event_window, fiber_map, envelope, bandpass_hz):
    event, window = event_window
    expected = window.counts if bandpass_hz is None else plot_event.bandpass(window.counts, window.dt, bandpass_hz)
    if envelope:
        expected = np.abs(hilbert(expected, axis=0))
    with (
        patch.object(plt.Figure, "savefig"),
        patch("beaverfiber.segy_export.write_segy") as export,
        patch.object(plot_event, "waterfall_image", wraps=plot_event.waterfall_image) as image,
        patch.object(plot_event, "mean_psd", wraps=plot_event.mean_psd) as psd,
    ):
        plot_event.plot_window(
            event,
            window,
            Path("test.png"),
            show=False,
            normalize_channels=False,
            bandpass_hz=bandpass_hz,
            interpolation="nearest",
            clip_quantile=1.0,
            write_segy=True,
            envelope=envelope,
            fiber_map=fiber_map,
        )
    np.testing.assert_allclose(export.call_args.args[2], expected)
    assert export.call_args.args[4] is fiber_map
    np.testing.assert_allclose(image.call_args.args[2], expected)
    np.testing.assert_allclose(np.concatenate([call.args[0] for call in psd.call_args_list]), expected)
    assert (image.call_args.kwargs["vmin"] == 0) == envelope


def test_plot_events_forwards_envelope_and_fiber_map(event_window, fiber_map):
    event, window = event_window
    with (
        patch.object(plot_event, "read_events", return_value=[event]),
        patch.object(plot_event, "scan_recordings", return_value=[]),
        patch.object(plot_event, "extract_window", return_value=window),
        patch("beaverfiber.fiber_map.load_fiber_map", return_value=fiber_map) as load,
        patch.object(plot_event, "plot_window") as plot,
    ):
        plot_event.plot_events(
            ["TST-1"],
            measurements=["test"],
            time_delta=timedelta(),
            noise_seconds=1,
            signal_seconds=1,
            fiber_range_m=None,
            normalize_channels=False,
            bandpass_hz=None,
            interpolation="nearest",
            clip_quantile=1.0,
            data_folder="data",
            event_list="events.csv",
            output_dir="outputs",
            fiber_map="map.gpkg",
            show=False,
            write_segy=True,
            envelope=True,
        )
    load.assert_called_once_with("map.gpkg")
    assert plot.call_args.kwargs["envelope"]
    assert plot.call_args.kwargs["fiber_map"] is fiber_map
