"""One marble splits in two on every bounce until a picture appears.

This file is plain numpy: it knows where every marble is and what colour it has
at any moment. It does not need Blender, and there is no physics solver. Each
hop is an exact parabola, so the result is the same on every run.
"""
import numpy as np
from PIL import Image, ImageOps

SIZE = 32          # the picture becomes 32 x 32 marbles
SPLITS = 10        # 2 ** 10 = 1,024
GRAVITY = 4.6      # m/s2, lower than Earth so the hops are easy to follow
WIDTH = 4.0        # width of the finished picture in metres
REWIND = 1.3       # seconds to fold everything back into one marble


def to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)


def load_picture(path):
    """Centre-crop to a square, shrink to 32 x 32, return linear RGB (row 0 = bottom)."""
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
    flat = Image.new("RGBA", im.size, (14, 17, 24, 255))
    flat.alpha_composite(im)
    small = ImageOps.fit(flat.convert("RGB"), (SIZE, SIZE), Image.Resampling.LANCZOS)
    return to_linear(np.asarray(small, float) / 255)[::-1]


class Marbles:
    def __init__(self, picture, period=1.0):
        self.period = period
        self.hop = GRAVITY * period ** 2 / 8                 # height of one hop
        leaf = WIDTH / SIZE * 0.46                            # radius of the smallest marble
        self.generations = [self._generation(picture, k) for k in range(SPLITS + 1)]
        # Volume is kept: two children weigh as much as their parent.
        self.radius = [leaf * 2 ** ((SPLITS - k) / 3) for k in range(SPLITS + 1)]
        self.first_landing = period / 2
        self.reveal = self.first_landing + SPLITS * period    # the picture has landed
        self.rewind_at = self.reveal + period                 # after one last hop together
        self.duration = self.rewind_at + REWIND

    @staticmethod
    def _generation(picture, k):
        """Merge the picture into 2 ** k blocks: block centres (x, y) and mean colours."""
        cols, rows = 2 ** ((k + 1) // 2), 2 ** (k // 2)
        blocks = picture.reshape(rows, SIZE // rows, cols, SIZE // cols, 3)
        x = (np.arange(cols) + 0.5) / cols - 0.5
        y = (np.arange(rows) + 0.5) / rows - 0.5
        gx, gy = np.meshgrid(x * WIDTH, y * WIDTH)
        return np.dstack([gx, gy]), blocks.mean(axis=(1, 3))

    def _parents(self, k):
        """For every marble of generation k, where its parent (generation k - 1) stood."""
        axis = 1 if k % 2 else 0                              # odd splits go sideways
        return np.repeat(self.generations[k - 1][0], 2, axis=axis)

    def _hop(self, k, s):
        """Generation k, a fraction s (0..1) into its hop from the parent's landing spot."""
        xy, colour = self.generations[k]
        start = self._parents(k)
        grow = max(0.0, 1 - s / 0.4) ** 2                     # newborn marbles shrink to size
        r = self.radius[k] + (self.radius[k - 1] - self.radius[k]) * grow
        return start + (xy - start) * s, r + 4 * self.hop * s * (1 - s), r, colour

    def at(self, t):
        """Positions (n, 3), radius and linear colours (n, 3) at time t in seconds."""
        t = t % self.duration
        if t >= self.rewind_at:                               # play the story backwards, fast
            u = (t - self.rewind_at) / REWIND
            t = self.reveal * (1 - u * u * (3 - 2 * u))
        if t < self.first_landing:
            xy, colour = self.generations[0]
            r = self.radius[0]
            z = r + self.hop * (1 - (t / self.first_landing) ** 2)
        elif t < self.reveal:
            k, s = divmod((t - self.first_landing) / self.period, 1)
            xy, z, r, colour = self._hop(min(int(k) + 1, SPLITS), s)
        else:                                                 # the whole picture hops once
            s = (t - self.reveal) / self.period
            xy, colour = self.generations[SPLITS]
            r = self.radius[SPLITS]
            z = r + 4 * self.hop * 0.5 * s * (1 - s)
        xy = xy.reshape(-1, 2)
        return np.column_stack([xy, np.full(len(xy), z)]), r, colour.reshape(-1, 3)
