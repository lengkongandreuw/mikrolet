"""Make paint variants of the VEH-01 atlas by recolouring its blue body paint.

  python Tools/Make-Paint-Atlases.py
Output: Assets/_Mikrolet/Art/Vehicles/VEH01/Paint/VEH01_Paint_<id>.png (1024 px)
Only strongly blue pixels change, with a soft edge, so glass, lights, chrome,
the cream stripe and rubber keep their colours. Shading is kept by scaling the
target colour with each pixel's brightness relative to the stock body blue.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'Assets/_Mikrolet/Art/Vehicles/VEH01/VEH01_BaseColor.jpg'
OUT = ROOT / 'Assets/_Mikrolet/Art/Vehicles/VEH01/Paint'
SIZE = 1024
STOCK_VALUE = 0.70  # median brightness of the stock body blue
PAINTS = {'mint': '#7FCFB4', 'tomato': '#E0563F', 'mustard': '#E8B04A'}


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0, 1)
    return t * t * (3 - 2 * t)


def main():
    rgb = np.asarray(Image.open(SOURCE).convert('RGB').resize((SIZE, SIZE), Image.LANCZOS)).astype(np.float32) / 255
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    high, low = rgb.max(2), rgb.min(2)
    delta = np.maximum(high - low, 1e-6)
    sat = np.where(high > 0, (high - low) / np.maximum(high, 1e-6), 0)
    hue = np.where(high == r, ((g - b) / delta) % 6, np.where(high == g, (b - r) / delta + 2, (r - g) / delta + 4)) / 6
    weight = (smoothstep(0.47, 0.53, hue) * (1 - smoothstep(0.67, 0.72, hue))
              * smoothstep(0.22, 0.34, sat) * smoothstep(0.10, 0.18, high))[..., None]
    shade = np.clip(high / STOCK_VALUE, 0, 1.35)[..., None]
    OUT.mkdir(parents=True, exist_ok=True)
    for paint, hex_colour in PAINTS.items():
        target = np.array([int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
        painted = np.clip(target * shade, 0, 1)
        result = rgb * (1 - weight) + painted * weight
        Image.fromarray((result * 255 + 0.5).astype(np.uint8)).save(OUT / f'VEH01_Paint_{paint}.png', optimize=True)
        print('saved', paint)


main()
