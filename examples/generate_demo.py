"""Generate original synthetic test art; no external images required."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image


def generate(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261216)
    h, w = 180, 240
    base = np.full((h, w, 3), (32, 36, 44), np.uint8)
    base[20:150, 25:190] = (88, 132, 150)
    for _ in range(170):
        x, y = rng.integers([29, 24], [185, 145]); r = int(rng.integers(1, 5))
        cv2.circle(base, (int(x), int(y)), r, tuple(int(v) for v in rng.integers(30, 225, 3)), -1)
    base[90:116, 105:135] = (88, 132, 150)
    edit = np.zeros((h, w), np.uint8); edit[95:110, 111:129] = 255
    protect = np.zeros_like(edit); protect[101:105, 119:122] = 255
    damaged = base.copy(); damaged[(edit > 0) & (protect == 0)] = (255, 35, 75)
    damaged[protect > 0] = (88, 132, 150)
    anchor = np.zeros_like(edit); anchor[20:150, 25:190] = 255
    anchor[85:120, 100:140] = 0
    frames, clean, transforms = [], [], []
    for dx, dy in [(0, 0), (6, 4), (12, 8), (3, 10)]:
        m = np.float64([[1, 0, dx], [0, 1, dy]])
        transforms.append(m)
        frames.append(cv2.warpAffine(damaged, m, (w, h), flags=cv2.INTER_NEAREST, borderValue=(32, 36, 44)))
        clean.append(cv2.warpAffine(base, m, (w, h), flags=cv2.INTER_NEAREST, borderValue=(32, 36, 44)))
    durations = [80, 120, 160, 200]
    images = [Image.fromarray(f) for f in frames]
    images[0].save(folder/'input.gif', save_all=True, append_images=images[1:], duration=durations, loop=2, disposal=2)
    for name, mask in [('mask', edit), ('protect', protect), ('anchor', anchor)]:
        Image.fromarray(mask).save(folder/f'{name}.png')
    return frames, clean, transforms, edit, protect, anchor, durations


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('directory', type=Path)
    generate(p.parse_args().directory)
