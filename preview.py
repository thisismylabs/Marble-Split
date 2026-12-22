"""Fast flat preview without Blender:  python preview.py picture.jpg preview.gif"""
import sys

import numpy as np
from PIL import Image, ImageDraw

from split import WIDTH, Marbles, load_picture, to_srgb

SIZE, FPS = 480, 20
EYE, LOOK_AT, FOCAL = np.array([0, -9.0, 7.0]), np.array([0, 0, 0.3]), 900


def draw(marbles, t):
    pos, r, colour = marbles.at(t)
    forward = (LOOK_AT - EYE) / np.linalg.norm(LOOK_AT - EYE)
    right = np.array([1.0, 0, 0])
    up = np.cross(right, forward)

    def project(p):
        v = np.asarray(p, float) - EYE
        depth = v @ forward
        return SIZE / 2 + FOCAL * (v @ right) / depth, SIZE / 2 - FOCAL * (v @ up) / depth, depth

    im = Image.new("RGB", (SIZE, SIZE), (14, 17, 24))
    d = ImageDraw.Draw(im)
    h = WIDTH / 2 * 1.08
    x, y, _ = project([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)])
    d.polygon(list(zip(x, y)), fill=(30, 34, 46))
    x, y, depth = project(pos)
    rgb = (np.clip(to_srgb(colour), 0, 1) * 255).astype(int)
    for i in np.argsort(-depth):
        q = FOCAL * r / depth[i]
        d.ellipse((x[i] - q, y[i] - q, x[i] + q, y[i] + q), fill=tuple(int(c) for c in rgb[i]))
    return im


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    m = Marbles(load_picture(sys.argv[1]))
    frames = [draw(m, i / FPS) for i in range(round(m.duration * FPS))]
    frames[0].save(sys.argv[2], save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0)
    print(f"{sys.argv[2]}: {m.duration:.1f} s, {len(frames)} frames")
