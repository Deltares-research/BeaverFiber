import sqlite3
import struct
from contextlib import closing

import numpy as np

from beaverfiber.segy_export import write_segy


def read_segy(path, traces):
    raw = path.read_bytes()
    samples = struct.unpack(">H", raw[3220:3222])[0]
    size = 240 + 4 * samples
    assert len(raw) == 3600 + traces * size
    headers = [raw[3600 + i * size : 3840 + i * size] for i in range(traces)]
    return raw[:3200].decode("ascii"), headers, raw


def test_trace_headers_hold_channel_offset_and_rd_coordinates(tmp_path, event_window, fiber_map, fiber_map_path):
    event, window = event_window
    output = tmp_path / "event.sgy"
    write_segy(event, window, window.counts, output, fiber_map)

    text, headers, _ = read_segy(output, len(window.channels))
    with closing(sqlite3.connect(fiber_map_path)) as connection:
        rd = {c: (x, y) for c, x, y in connection.execute("SELECT channel, rd_x, rd_y FROM das_channels")}
    for header, channel, distance in zip(headers, window.channels, window.distances, strict=True):
        assert struct.unpack(">i", header[12:16])[0] == channel
        assert struct.unpack(">i", header[36:40])[0] == round(distance * 1000)
        assert struct.unpack(">h", header[70:72])[0] == -1000
        assert struct.unpack(">h", header[88:90])[0] == 1
        source, receiver, cdp = (struct.unpack(">ii", header[a : a + 8]) for a in (72, 80, 180))
        assert source == receiver == cdp
        expected = (0, 0) if rd[channel][0] is None else tuple(round(v * 1000) for v in rd[channel])
        assert source == expected
    assert "NO RD POSITION (X/Y = 0) FOR CHANNEL IDS: 56-60" in text
    assert text[38 * 80 :].startswith("C39 SEG Y REV1")
    assert text[39 * 80 :].startswith("C40 END TEXTUAL HEADER")


def test_samples_are_big_endian_float32(tmp_path, event_window, fiber_map):
    event, window = event_window
    output = tmp_path / "event.sgy"
    write_segy(event, window, window.counts, output, fiber_map)
    *_, raw = read_segy(output, len(window.channels))
    first = np.frombuffer(raw, ">f4", count=len(window.timestamps), offset=3600 + 240)
    np.testing.assert_allclose(first, window.counts[:, 0].astype(np.float32))
