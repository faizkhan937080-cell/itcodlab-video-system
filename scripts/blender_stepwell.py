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


ASSETS = {"dir": None}


def _img(bpy, nodes, role, mp, nonc=False):
    from pathlib import Path
    d = ASSETS["dir"]
    if not d:
        return None
    for ext in ("jpg", "png", "exr"):
        f = Path(d) / f"{role}_{mp}.{ext}"
        if f.exists():
            n = nodes.new("ShaderNodeTexImage")
            n.image = bpy.data.images.load(str(f))
            if nonc:
                n.image.colorspace_settings.name = "Non-Color"
            return n
    return None


def pbr(bpy, name, role, col, scale=0.35, rough=0.85, tint=None):
    """CC0 Poly Haven PBR if the files were fetched, else flat colour. Object coordinates (scale applied) so blocks keep texel size."""
    m = mat(bpy, name, col, rough)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    d = _img(bpy, nt.nodes, role, "Diffuse")
    if not d:
        return m
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], d.inputs["Vector"])
    if tint:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs[0].default_value = 0.55
        mx.inputs[7].default_value = rgb(tint)
        nt.links.new(d.outputs["Color"], mx.inputs[6])
        nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    else:
        nt.links.new(d.outputs["Color"], b.inputs["Base Color"])
    r = _img(bpy, nt.nodes, role, "Rough", True)
    if r:
        nt.links.new(mp.outputs["Vector"], r.inputs["Vector"])
        nt.links.new(r.outputs["Color"], b.inputs["Roughness"])
    nrm = _img(bpy, nt.nodes, role, "nor_gl", True)
    if nrm:
        nt.links.new(mp.outputs["Vector"], nrm.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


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
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(m)
    return o


STATE = {"people": [], "rain": [], "steps": [], "noise": None, "cam_target": (0, 1, -2)}


def cyl(bpy, name, loc, r, h, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=16)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(m)
    return o


def sph(bpy, name, loc, r, m, sc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=14)
    o = bpy.context.active_object
    o.name = name
    o.scale = sc
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


def build(bpy, seed=5):
    rnd = random.Random(seed)
    W, D, DEPTH = 8.0, 8.0, 7.0
    z = 0.0
    for i, c in enumerate(STRATA):
        h = DEPTH / len(STRATA) * rnd.uniform(0.8, 1.2)
        m = pbr(bpy, f"strata{i}", "strata", c, 0.28, 0.95, tint=c)
        box(bpy, f"back{i}", (0, D / 2 + 1.0, -z - h / 2), (W + 14, 2.0, h), m)
        box(bpy, f"left{i}", (-W / 2 - 1.0, 0, -z - h / 2), (2.0, D + 14, h), m)
        box(bpy, f"right{i}", (W / 2 + 6, -3, -z - h / 2), (12, D + 6, h), m)
        z += h
    box(bpy, "floor", (0, 0, -DEPTH - 0.5), (W + 14, D + 14, 1.0), pbr(bpy, "floor", "strata", "#7A5A3B", 0.3, 1.0, tint="#7A5A3B"))
    sand = pbr(bpy, "sand", "sand", SAND, 0.25, 1.0)
    box(bpy, "ground_front", (0, -D / 2 - 14, -0.5), (80, 28, 1.0), sand)
    box(bpy, "ground_back", (0, D / 2 + 14, -0.5), (80, 24, 1.0), sand)
    box(bpy, "ground_left", (-24, 0, -0.5), (36, 60, 1.0), sand)
    box(bpy, "ground_right", (30, -3, -0.5), (36, 60, 1.0), sand)
    # water: fine grid, rippling bump (noise W animated per frame), glassy teal
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -DEPTH + 1.2))
    wp = bpy.context.active_object
    wp.scale = (W, D, 1)
    wp.name = "water"
    wm = mat(bpy, "water", WATER, 0.04, **{"Transmission Weight": 0.8, "IOR": 1.33})
    nt = wm.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 3.2
    nz.inputs["Detail"].default_value = 6
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.35
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    STATE["noise"] = nz
    wp.data.materials.append(wm)
    # stairs rebuilt from sandstone blocks: three flights
    sm = pbr(bpy, "steps", "sandstone", STEP, 0.45, 0.85, tint="#F0D9A8")
    n = 16
    steps = []
    for f in range(3):
        for i in range(n):
            t = i / (n - 1)
            if f == 0:
                x, y = W / 2 - 0.4 - t * (W - 1.0), D / 2 - 0.5
            elif f == 1:
                x, y = -W / 2 + 0.5, D / 2 - 0.9 - t * (D - 1.4)
            else:
                x, y = W / 2 - 1.3 - t * (W - 2.4), D / 2 - 1.6
            zz = -0.4 - (f * n + i) * (DEPTH - 2.0) / (3 * n)
            box(bpy, f"step{f}_{i}", (x, y, zz), (0.55 if f != 1 else 0.7, 0.55 if f == 1 else 0.8, 0.28), sm)
            steps.append((f, i, x, y, zz))
    STATE["steps"] = steps
    # walking people with pots: legs/arms swing, bob, move along a flight
    skin = ["#8A5A3C", "#9C6B48", "#7A4E34"]
    for k in range(20):
        f = rnd.randrange(3)
        fl = [s for s in steps if s[0] == f]
        c = rnd.choice(SKIRT)
        sk = mat(bpy, f"sk{k}", c, 0.7)
        tp = mat(bpy, f"to{k}", rnd.choice(["#F4F0E8", "#2E86C1", "#E67E22", "#F4F0E8"]), 0.7)
        sn = mat(bpy, f"sn{k}", rnd.choice(skin), 0.55)
        pt = mat(bpy, f"pt{k}", rnd.choice(["#C0562B", "#B8862B"]), 0.3, Metallic=0.3)
        parts = {"skirt": cyl(bpy, "skirt", (0, 0, 0), 0.13, 0.42, sk), "torso": cyl(bpy, "torso", (0, 0, 0), 0.085, 0.32, tp),
                 "head": sph(bpy, "head", (0, 0, 0), 0.075, sn), "pot": sph(bpy, "pot", (0, 0, 0), 0.1, pt, (1, 1, 1.1)),
                 "legL": cyl(bpy, "legL", (0, 0, 0), 0.03, 0.3, sn), "legR": cyl(bpy, "legR", (0, 0, 0), 0.03, 0.3, sn),
                 "armL": cyl(bpy, "armL", (0, 0, 0), 0.025, 0.3, sn), "armR": cyl(bpy, "armR", (0, 0, 0), 0.025, 0.3, sn)}
        STATE["people"].append({"parts": parts, "flight": fl, "u0": rnd.random(), "v": rnd.choice([-1, 1]) * rnd.uniform(0.006, 0.014), "ph": rnd.random() * 6})
    # rain streaks (re-positioned every frame)
    rm = mat(bpy, "rain", "#DDE6F0", 0.2, **{"Alpha": 0.35})
    for i in range(260):
        o = cyl(bpy, f"rain{i}", (0, 0, 0), 0.006, 0.7, rm)
        STATE["rain"].append((o, rnd.uniform(-10, 10), rnd.uniform(-12, 8), rnd.uniform(0, 12), rnd.uniform(0.45, 0.6)))
    # red crane + grab
    red = mat(bpy, "crane", "#C0392B", 0.45, Metallic=0.3)
    box(bpy, "crane_base", (-2.5, -9.0, 0.5), (3.0, 2.2, 1.0), mat(bpy, "tracks", "#3A2A24", 0.9))
    box(bpy, "crane_cab", (-2.5, -9.0, 1.7), (1.6, 1.6, 1.4), red)
    box(bpy, "crane_boom", (-1.0, -6.5, 4.0), (0.35, 6.5, 0.35), red)
    box(bpy, "grab", (0.0, -3.3, 2.2), (1.0, 0.9, 0.7), red)
    box(bpy, "cable", (0.0, -3.3, 4.0), (0.04, 0.04, 3.6), mat(bpy, "cab", "#222222", 0.5))
    bpy.ops.object.light_add(type="SUN", location=(6, -6, 12))
    s = bpy.context.active_object
    s.data.energy = 3.2
    s.data.angle = math.radians(1.2)
    s.rotation_euler = (math.radians(48), math.radians(8), math.radians(35))
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    from pathlib import Path
    hdr = next(iter(Path(ASSETS["dir"] or ".").glob("sky_hdri.*")), None) if ASSETS["dir"] else None
    if hdr:
        et = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
        et.image = bpy.data.images.load(str(hdr))
        w.node_tree.links.new(et.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.1
    else:
        bg.inputs["Color"].default_value = [0.45, 0.62, 0.9, 1]
    return {"W": W, "D": D, "DEPTH": DEPTH}


def pose(bpy, frame):
    """Per-frame motion: people walk (limb swing, bob), rain falls, water ripples."""
    for p in STATE["people"]:
        fl = p["flight"]
        u = (p["u0"] + frame * p["v"]) % 1.0
        i = min(len(fl) - 2, int(u * (len(fl) - 1)))
        k = u * (len(fl) - 1) - i
        a, b = fl[i], fl[i + 1]
        x, y, zz = a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k, a[4] + (b[4] - a[4]) * k
        top = zz + 0.14
        ph = frame * 0.55 + p["ph"]
        sw = math.sin(ph) * 0.5
        bob = abs(math.sin(ph)) * 0.015
        pr = p["parts"]
        face = math.atan2(b[3] - a[3], b[2] - a[2]) * (1 if p["v"] > 0 else 1) + (0 if p["v"] > 0 else math.pi)
        pr["skirt"].location = (x, y, top + 0.2 + bob)
        pr["torso"].location = (x, y, top + 0.58 + bob)
        pr["head"].location = (x, y, top + 0.84 + bob)
        pr["pot"].location = (x, y, top + 0.99 + bob)
        for nm, sgn in (("legL", 1), ("legR", -1)):
            pr[nm].location = (x + math.sin(face) * 0.04 * sgn, y - math.cos(face) * 0.04 * sgn, top + 0.0 + 0.15)
            pr[nm].rotation_euler = (sw * sgn * math.cos(face), sw * sgn * math.sin(face), 0)
        for nm, sgn in (("armL", 1), ("armR", -1)):
            pr[nm].location = (x + math.sin(face) * 0.12 * sgn, y - math.cos(face) * 0.12 * sgn, top + 0.62 + bob)
            pr[nm].rotation_euler = (-sw * sgn * math.cos(face), -sw * sgn * math.sin(face), 0)
        for o in pr.values():
            o.rotation_euler[2] = face if o not in (pr["legL"], pr["legR"], pr["armL"], pr["armR"]) else o.rotation_euler[2]
    for o, x, y, z0, sp in STATE["rain"]:
        o.location = (x, y, 12 - ((z0 + frame * sp) % 12.5))
    if STATE["noise"] is not None:
        STATE["noise"].inputs["W"].default_value = frame * 0.05


def camera(bpy, frame, total=150):
    import mathutils
    t = min(1.0, frame / total)
    cam = bpy.data.objects.get("cam")
    if not cam:
        bpy.ops.object.camera_add()
        cam = bpy.context.active_object
        cam.name = "cam"
        cam.data.lens = 30
    bpy.context.scene.camera = cam
    ang = math.radians(-18 + 36 * t)
    r = 13.0 - 4.5 * t
    cam.location = (math.sin(ang) * r, -math.cos(ang) * r, 9.0 - 7.0 * t)
    tgt = (0.0, 1.0, -2.0 - 2.2 * t)
    d = [tgt[i] - cam.location[i] for i in range(3)]
    cam.rotation_euler = mathutils.Vector(d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = math.sqrt(sum(x * x for x in d))
    cam.data.dof.aperture_fstop = 4.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/stepwell")
    ap.add_argument("--frames", default="0")
    ap.add_argument("--w", type=int, default=540)
    ap.add_argument("--h", type=int, default=960)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--assets", default="")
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
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.view_transform = "Filmic" if "Filmic" in [x.identifier for x in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    ASSETS['dir'] = a.assets or None
    t0 = time.time()
    build(bpy)
    t_build = time.time() - t0
    out = []
    for f in [int(x) for x in a.frames.split(",")]:
        camera(bpy, f)
        pose(bpy, f)
        sc.render.filepath = f"{a.out}/frame_{f:04d}.png"
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        out.append({"frame": f, "sec": round(time.time() - t1, 1)})
    print("STEPWELL_TIMING", json.dumps({"build_s": round(t_build, 1), "w": a.w, "h": a.h, "samples": a.samples, "frames": out}))


if __name__ == "__main__":
    main()
