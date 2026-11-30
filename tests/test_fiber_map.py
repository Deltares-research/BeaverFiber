import numpy as np

from beaverfiber.fiber_map import channel_ranges, upsample_fiber


def test_channel_positions_are_nan_for_unmapped_channels(fiber_map):
    positions = fiber_map.channel_positions(np.array([20, 62, 1236]))
    assert np.isnan(positions[[0, 2]]).all()
    np.testing.assert_allclose(positions[1], fiber_map.position(fiber_map.chainage[:1])[0])


def test_upsampling_skips_unmapped_channels_and_keeps_channel_values(fiber_map):
    channels = np.array([56, 58, 60, 62, 64, 66])
    fiber = upsample_fiber(fiber_map, channels, channels * 1.0213, factor=4)
    assert list(fiber.columns) == [3, 4, 5]
    assert len(fiber.channel) == 9
    values = np.arange(6, dtype=float)[None, :]
    np.testing.assert_allclose(fiber.interpolate(values)[0, ::4], [3, 4, 5])


def test_channel_ranges():
    assert channel_ranges(np.array([20, 22, 24, 30])) == "20-24, 30"
    assert channel_ranges(np.array([], dtype=int)) == ""
