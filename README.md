# Marble Split

One marble drops, bounces and splits in two. Ten splits later, 1,024 marbles are your picture.

![One marble splits into 1,024 and lands as a heart, rendered in Blender](examples/heart-blender.gif)

This is the small, free version of the idea behind the videos on [@thisismy.labs](https://www.instagram.com/thisismy.labs/). The videos there use a bigger private engine with up to 16,384 marbles and their own studio look, so this repo will not produce identical clips.

## Try it in a minute (no Blender)

```bash
pip install -r requirements.txt
python preview.py examples/heart.png preview.gif
```

![The flat preview of the same heart](examples/heart.gif)

Swap in your own picture. Simple shapes with strong colours work best, because 32 × 32 is very few pixels.

## Render it with Blender

You need Python 3.11, [ffmpeg](https://ffmpeg.org) and Blender as a Python module:

```bash
pip install "bpy==4.5.*"
python render.py examples/heart.png heart.mp4 --still 10.5  # one frame first
python render.py examples/heart.png heart.mp4               # the full video
```

The video is vertical (1080 × 1920) and about 13 seconds long. A GPU helps a lot. For a quick draft use `--size 540 --samples 16 --fps 15`. If a render stops, run the same command again and it continues. If you change the picture or a setting, delete the `_frames` folder first.

## How it works

1. **Shrink.** The picture becomes 32 × 32 pixels, one per marble.
2. **Merge backwards.** Neighbouring blocks are merged in pairs, ten times, until one marble is left. Each parent stands in the middle of its two children and has their average colour.
3. **Play it forwards.** Every marble hops from its parent's landing spot to its own. The height is `z = r + g·t·(P − t) / 2`, a true gravity arc that lasts `P` seconds.
4. **Render.** Blender adds the light and shadows.

There is no collision solver. The path of every marble is calculated, so the picture always lands exactly. All of it is in [`split.py`](split.py), about 100 lines.

Run the checks with `pip install pytest` and `pytest`.

## Things to change

Open `split.py`: `GRAVITY` changes how high the marbles hop, `REWIND` how fast they fold back. In `render.py`, `CAMERA_START` and `CAMERA_END` set the camera move, and lights and materials are in `build_scene`.

## Licence

The code is [GPL-3.0-or-later](LICENSE), because it uses Blender's Python API. **Videos you make with it are yours**, including for commercial work. Only use pictures you have the right to use. The name "This is My Labs" and its logo are not part of the licence.

## Want me to make yours?

I make custom videos from your picture, in 1,024 or 16,384 marbles. You see a free preview first: [thisismyai.com/pixel](https://thisismyai.com/pixel/)
