"""Procedural STEPWELL cutaway for the Integrity reel (Blender bpy, Cycles). Reference look: reel-Df9trJcGWZO (layered strata cut,
zig-zag sandstone steps rebuilt block by block, teal water, many small people with pots, red crane, warm sun, descending camera).
Run only on the worker: python -m scripts.blender_stepwell --out DIR --frames 0,60 --w 540 --h 960 --samples 32
Everything is procedural (no downloaded models). Timing per frame is printed as JSON (STEPWELL_TIMING)."""
import argparse
import json
import math
import random
import sys
import time

STRATA = ["#C9A56B", "#B07F4A", "#D8BE8A", "#8F6A44", "#C79A62", "#6E5237", "#BFA27A", "#9C7448", "#7A5A3B"]
SAND, STEP, WATER = "#D9B985", "#E0B873", "#1D8F86"
SKIRT = ["#C0392B", "#2E86C1", "#1E8449", "#D4AC0D", "#8E44AD", "#E67E22", "#16A085"]


def rgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def mat(bpy, name, col, rough=0.8, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb(col)
    b.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        if k in b.inputs:
            b.inputs[k].default_value = v
    return m


def box(bpy, name, loc, size, m):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    o.data.materials.append(m)
    return o


def build(bpy, seed=5):
    rnd = random.Random(seed)
    W, D, DEPTH = 8.0, 8.0, 7.0               # pit footprint (x, y) and depth (z down)
    # cut-away strata walls (back wall y=+D/2 and left wall x=-W/2 are solid; front and right are open = the cutaway)
    z = 0.0
    for i, c in enumerate(STRATA):
        h = DEPTH / len(STRATA) * rnd.uniform(0.8, 1.2)
        m = mat(bpy, f"strata{i}", c, 0.95)
        box(bpy, f"back{i}", (0, D / 2 + 1.0, -z - h / 2), (W + 14, 2.0, h), m)
        box(bpy, f"left{i}", (-W / 2 - 1.0, 0, -z - h / 2), (2.0, D + 14, h), m)
        box(bpy, f"right{i}", (W / 2 + 6, -3, -z - h / 2), (12, D + 6, h), m)
        z += h
    floor = mat(bpy, "floor", "#7A5A3B", 1.0)
    box(bpy, "floor", (0, 0, -DEPTH - 0.5), (W + 14, D + 14, 1.0), floor)
    ground = mat(bpy, "sand", SAND, 1.0)
    box(bpy, "ground_front", (0, -D / 2 - 14, -0.5), (80, 28, 1.0), ground)     # sand in front of the pit (the pit itself stays open)
    box(bpy, "ground_back", (0, D / 2 + 14, -0.5), (80, 24, 1.0), ground)
    # water
    wm = mat(bpy, "water", WATER, 0.03, **{"Transmission Weight": 0.85, "IOR": 1.33, "Alpha": 0.95})
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -DEPTH + 1.2))
    wp = bpy.context.active_object
    wp.scale = (W, D, 1)
    wp.data.materials.append(wm)
    wp.name = "water"
    # zig-zag stairs of sandstone blocks (three flights on the back/left walls, built from blocks)
    sm = mat(bpy, "steps", STEP, 0.85)
    steps = []
    n = 16
    for f in range(3):
        for i in range(n):
            t = i / (n - 1)
            if f == 0:   # along the back wall, going right to left, descending
                x, y = W / 2 - 0.4 - t * (W - 1.0), D / 2 - 0.5
            elif f == 1:  # along the left wall, going towards the camera
                x, y = -W / 2 + 0.5, D / 2 - 0.9 - t * (D - 1.4)
            else:        # along the front-right edge back along the back wall again (inner flight)
                x, y = W / 2 - 1.3 - t * (W - 2.4), D / 2 - 1.6
            zz = -0.4 - (f * n + i) * (DEPTH - 2.0) / (3 * n)
            b = box(bpy, f"step{f}_{i}", (x, y, zz), (0.55 if f != 1 else 0.7, 0.55 if f == 1 else 0.8, 0.28), sm)
            steps.append((x, y, zz))
    # people with pots standing on steps
    for k in range(18):
        x, y, zz = steps[rnd.randrange(len(steps))]
        c = rnd.choice(SKIRT)
        top = zz + 0.14
        box(bpy, f"skirt{k}", (x, y - 0.05, top + 0.2), (0.22, 0.18, 0.4), mat(bpy, f"sk{k}", c, 0.7))
        box(bpy, f"torso{k}", (x, y - 0.05, top + 0.55), (0.2, 0.14, 0.3), mat(bpy, f"to{k}", rnd.choice(["#F4F0E8", "#2E86C1", "#E67E22"]), 0.7))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.095, location=(x, y - 0.05, top + 0.82))
        bpy.context.active_object.data.materials.append(mat(bpy, f"sh{k}", "#8A5A3C", 0.6))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(x, y - 0.05, top + 0.98))
        bpy.context.active_object.data.materials.append(mat(bpy, f"pot{k}", "#C0562B", 0.35, Metallic=0.2))
    # red crane + grab above the pit
    red = mat(bpy, "crane", "#C0392B", 0.5, Metallic=0.2)
    box(bpy, "crane_base", (-2.5, -9.0, 0.5), (3.0, 2.2, 1.0), mat(bpy, "tracks", "#3A2A24", 0.9))
    box(bpy, "crane_cab", (-2.5, -9.0, 1.7), (1.6, 1.6, 1.4), red)
    box(bpy, "crane_boom", (-1.0, -6.5, 4.0), (0.35, 6.5, 0.35), red)
    box(bpy, "grab", (0.0, -3.3, 2.2), (1.0, 0.9, 0.7), red)
    box(bpy, "cable", (0.0, -3.3, 4.0), (0.04, 0.04, 3.6), mat(bpy, "cab", "#222222", 0.5))
    # sun + sky
    bpy.ops.object.light_add(type="SUN", location=(6, -6, 12))
    s = bpy.context.active_object
    s.data.energy = 4.5
    s.rotation_euler = (math.radians(48), math.radians(8), math.radians(35))
    w = bpy.data.worlds.new('sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = [0.45, 0.62, 0.9, 1]
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    return {"W": W, "D": D, "DEPTH": DEPTH}


def camera(bpy, frame, total=150):
    t = min(1.0, frame / total)
    cam = bpy.data.objects.get("cam")
    if not cam:
        bpy.ops.object.camera_add()
        cam = bpy.context.active_object
        cam.name = "cam"
        cam.data.lens = 28
    bpy.context.scene.camera = cam
    ang = math.radians(-18 + 36 * t)                    # orbit
    r = 13.0 - 4.5 * t
    cam.location = (math.sin(ang) * r, -math.cos(ang) * r, 9.0 - 7.0 * t)   # descends towards the pit
    tgt = (0.0, 1.0, -2.0 - 2.2 * t)
    d = [tgt[i] - cam.location[i] for i in range(3)]
    import mathutils
    cam.rotation_euler = mathutils.Vector(d).to_track_quat('-Z', 'Y').to_euler()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/stepwell")
    ap.add_argument("--frames", default="0")
    ap.add_argument("--w", type=int, default=540)
    ap.add_argument("--h", type=int, default=960)
    ap.add_argument("--samples", type=int, default=32)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = a.samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = a.w, a.h
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Filmic" if "Filmic" in [x.identifier for x in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    t0 = time.time()
    build(bpy)
    t_build = time.time() - t0
    out = []
    for f in [int(x) for x in a.frames.split(",")]:
        camera(bpy, f)
        sc.render.filepath = f"{a.out}/frame_{f:04d}.png"
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        out.append({"frame": f, "sec": round(time.time() - t1, 1)})
    print("STEPWELL_TIMING", json.dumps({"build_s": round(t_build, 1), "w": a.w, "h": a.h, "samples": a.samples, "frames": out}))


if __name__ == "__main__":
    main()
