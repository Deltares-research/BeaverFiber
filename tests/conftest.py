from datetime import UTC, datetime, timedelta
from pathlib import Path

import matplotlib
import numpy as np
import pytest

from beaverfiber.fiber_map import load_fiber_map
from beaverfiber.plot_event import Event, Window

matplotlib.use("Agg")

FIBER_MAP = Path(__file__).resolve().parents[1] / "channel_fiber_map" / "channel_mapped_fiber.gpkg"


@pytest.fixture(scope="session")
def fiber_map_path():
    return FIBER_MAP


@pytest.fixture(scope="session")
def fiber_map():
    return load_fiber_map(FIBER_MAP)


@pytest.fixture
def event_window():
    """2.56 s of synthetic data on channels 56-66: 56-60 have no RD position, 62-66 do."""
    dt = 0.01
    times = np.arange(256) * dt
    channels = np.arange(56, 68, 2)
    counts = np.column_stack(
        [np.sin(2 * np.pi * (8 + i) * times) + 0.3 * np.sin(2 * np.pi * 30 * times) for i in range(len(channels))]
    )
    start = datetime(2026, 1, 1, tzinfo=UTC)
    event = Event("TST-1", "test", start + timedelta(seconds=1.28), start, start + timedelta(seconds=2.56))
    window = Window(counts, start.timestamp() + times, channels, channels * 1.0213, dt)
    return event, window
