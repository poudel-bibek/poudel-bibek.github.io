"""The measured heights of the Annapurna range, and how to read them anywhere in meters.

terrain/annapurna.npz holds zoom-12 Terrain Tiles (about 30 m apart, heights in eighths of a meter). About 0.7% of it,
where the satellite saw nothing, was rebuilt from the ground around it."""
import os
import numpy as np
from scipy.ndimage import map_coordinates, spline_filter

HERE = os.path.dirname(os.path.abspath(__file__))
WORLD = 2 ** 12 * 256            # width of the whole map in pixels at this zoom
EARTH = 6371000.
HOME = 28.22, 83.96              # every position is in meters east and north of this point, just south of Pokhara


def heights():
    f = np.load(HERE + "/terrain/annapurna.npz")
    return f["height"].astype(np.float32) / 8, f["origin"]


def pixel(east, north, origin):
    lat = HOME[0] + np.degrees(north / EARTH)
    lon = HOME[1] + np.degrees(east / (EARTH * np.cos(np.radians((lat + HOME[0]) / 2))))
    row = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * WORLD - origin[1] - .5
    return row, (lon + 180) / 360 * WORLD - origin[0] - .5


def grid(east0, east1, north0, north1, cell):
    """heights on an even grid of square cells"""
    h, origin = heights(); smooth = spline_filter(h, order=3, output=np.float32)
    e, n = np.arange(east0, east1, cell), np.arange(north0, north1, cell); out = np.empty((len(n), len(e)), np.float32)
    for i in range(0, len(n), 200):
        out[i:i + 200] = map_coordinates(smooth, pixel(*np.meshgrid(e, n[i:i + 200]), origin), order=3, prefilter=False, mode="nearest")
    return out
