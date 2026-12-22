"""Render the marbles with Blender (Cycles).

  python render.py picture.jpg out.mp4

Options: --size 1080  --fps 30  --samples 32  --still 10.5 (one PNG at that second)
Frames are kept in <out>_frames, so a stopped render continues where it left off.
Needs `pip install bpy` (Blender as a Python module), see the README.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Vector

from split import WIDTH, Marbles, load_picture

CAMERA_START = Vector((0, -11.5, 10.5))       # low, to see the hops
CAMERA_END = Vector((0, -5.0, 14.8))          # high, to read the picture


def material(name, colour=None, roughness=0.4):
    """A plain glossy material. Without a colour it takes each object's own colour."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = roughness
    if colour is None:
        info = mat.node_tree.nodes.new("ShaderNodeObjectInfo")
        mat.node_tree.links.new(info.outputs["Color"], shader.inputs["Base Color"])
    else:
        shader.inputs["Base Color"].default_value = (*colour, 1)
    return mat


def add_light(scene, name, location, size, power):
    data = bpy.data.lights.new(name, "AREA")
    data.size, data.energy = size, power
    lamp = bpy.data.objects.new(name, data)
    lamp.location = location
    lamp.rotation_euler = (Vector((0, 0, 0)) - lamp.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(lamp)


def use_gpu(scene):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except TypeError:
            continue
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            return kind
    return "CPU"


def build_scene(size, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = size, size * 16 // 9
    scene.render.image_settings.file_format = "PNG"
    device = use_gpu(scene)

    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.055, 0.07, 1)
    scene.world = world

    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -0.15))
    bpy.context.object.data.materials.append(material("Floor", (0.10, 0.11, 0.14), 0.7))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.075))
    bpy.context.object.scale = (WIDTH * 1.1, WIDTH * 1.1, 0.15)
    bpy.context.object.data.materials.append(material("Board", (0.02, 0.022, 0.03), 0.3))

    add_light(scene, "Key", (-5, -4, 8), 4, 700)
    add_light(scene, "Fill", (6, -5, 5), 6, 220)
    add_light(scene, "Rim", (0, 7, 6), 5, 350)

    lens = bpy.data.cameras.new("Camera")
    lens.lens = 60
    camera = bpy.data.objects.new("Camera", lens)
    scene.collection.objects.link(camera)
    scene.camera = camera
    return scene, device


def build_marbles(scene, count):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1)
    first = bpy.context.object
    bpy.ops.object.shade_smooth()
    first.data.materials.append(material("Marble", None, 0.25))
    balls = [first]
    for _ in range(count - 1):
        ball = first.copy()                                   # shares the mesh, own colour
        scene.collection.objects.link(ball)
        balls.append(ball)
    return balls


def move_camera(camera, marbles, t):
    """Rise while the last four splits land, come back down during the rewind."""
    if t < marbles.rewind_at:
        u = (t - marbles.reveal + 4 * marbles.period) / (4 * marbles.period)
    else:
        u = (marbles.duration - t) / (marbles.duration - marbles.rewind_at)
    u = min(1.0, max(0.0, u))
    camera.location = CAMERA_START.lerp(CAMERA_END, u * u * (3 - 2 * u))
    camera.rotation_euler = (Vector((0, 0, 0.3)) - camera.location).to_track_quat("-Z", "Y").to_euler()


def show(balls, marbles, t):
    move_camera(bpy.context.scene.camera, marbles, t % marbles.duration)
    pos, r, colour = marbles.at(t)
    for i, ball in enumerate(balls):
        ball.hide_render = i >= len(pos)
        if i < len(pos):
            ball.location = pos[i]
            ball.scale = (r, r, r)
            ball.color = (*colour[i], 1)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(prog="render.py")
    p.add_argument("picture")
    p.add_argument("out")
    p.add_argument("--size", type=int, default=1080)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--still", type=float)
    a = p.parse_args(argv)
    marbles = Marbles(load_picture(a.picture))
    scene, device = build_scene(a.size, a.samples)
    balls = build_marbles(scene, len(marbles.at(marbles.reveal)[0]))
    out = Path(a.out).resolve()

    if a.still is not None:
        show(balls, marbles, a.still)
        scene.render.filepath = str(out.with_suffix(".png"))
        bpy.ops.render.render(write_still=True)
        return

    frames = out.with_name(out.stem + "_frames")
    frames.mkdir(parents=True, exist_ok=True)
    total = round(marbles.duration * a.fps)
    for i in range(total):
        target = frames / f"{i:05d}.png"
        if target.exists():
            continue
        show(balls, marbles, i / a.fps)
        part = frames / "part.png"
        scene.render.filepath = str(part)
        bpy.ops.render.render(write_still=True)
        part.replace(target)
        print(f"frame {i + 1}/{total} on {device}", flush=True)
    if not shutil.which("ffmpeg"):
        sys.exit(f"Frames are in {frames}. Install ffmpeg to turn them into a video.")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(a.fps), "-i", str(frames / "%05d.png"),
                    "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", str(out)], check=True)
    print("saved", out)


if __name__ == "__main__":
    main()
