"""Plaster-room set with window light, props, Cycles macro-DOF setup, lineup + face close-up render."""
import bpy, math, sys, time
from mathutils import Vector
from . import materials as M
from . import characters as C
from . import geo

def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)

def room():
    pl = M.clay("plaster", (.55, .45, .34), rough=.92, ridge=6, smudge=5, bump=.15, sss=0, knife=.4)
    bpy.ops.mesh.primitive_plane_add(size=16, location=(0, 1.3, 2)); w = bpy.context.active_object
    w.rotation_euler = (math.pi/2, 0, 0); w.data.materials.append(pl)
    bpy.ops.mesh.primitive_cube_add(location=(0, .2, -.06)); t = bpy.context.active_object
    t.scale = (3.4, 1.2, .06); bpy.ops.object.transform_apply(scale=True)
    bv = t.modifiers.new("b", "BEVEL"); bv.width = .03; bv.segments = 4
    t.data.materials.append(M.clay("top", (.50, .38, .27), rough=.8, ridge=8, smudge=5, bump=.2, sss=0, knife=.5))
    bpy.ops.mesh.primitive_plane_add(size=16, location=(0, -2, -.2)); f = bpy.context.active_object; f.data.materials.append(M.plain("floor", (.35, .28, .22), rough=.9))
    # window
    sky = M.plain("sky", (.7, .8, 1), emit=(.75, .88, 1), strength=7)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-1.7, 1.28, 1.35)); g = bpy.context.active_object
    g.rotation_euler = (math.pi/2, 0, 0); g.scale = (.7, .8, 1); g.data.materials.append(sky)
    fr = M.clay("frame", (.20, .11, .06), rough=.6, ridge=60, bump=.5, knife=.8)
    for loc, sc in [((-1.7,1.26,2.1),(.78,.04,.05)),((-1.7,1.26,.6),(.78,.04,.05)),((-2.4,1.26,1.35),(.05,.04,.78)),((-1.0,1.26,1.35),(.05,.04,.78)),((-1.7,1.26,1.35),(.025,.03,.75))]:
        bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.active_object; o.scale = sc; o.data.materials.append(fr)
    # bokeh lights far back
    em = M.plain("bokeh", (1, .7, .35), emit=(1, .62, .25), strength=18)
    import random; r = random.Random(4)
    for i in range(16):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.035, location=(r.uniform(-1.2, 2.6), 1.2, r.uniform(1.2, 2.3)), segments=12, ring_count=8)
        bpy.context.active_object.data.materials.append(em)

def props():
    blue = M.clay("bowl", (.14, .20, .52), rough=.45, ridge=100, smudge=10, bump=.2, sss=.05)
    prof = [(0, 0), (.05, 0), (.07, .03), (.085, .06), (.09, .068), (.082, .068), (.07, .045), (.04, .015), (0, .012)]
    bg = geo.Bag(); bg.tube([Vector((0, 0, p[1])) for p in prof], [max(.002, p[0]) for p in prof], 24); o = bg.obj("bowl", blue, None, 2); o.location = (-.62, -.45, 0)
    wax = M.clay("candle", (.9, .82, .6), rough=.5, ridge=80, bump=.2, sss=.2)
    bg = geo.Bag(); bg.tube([Vector((0, 0, 0)), Vector((0, 0, .09)), Vector((0, 0, .12))], [.022, .02, .017], 20); c = bg.obj("candle", wax, None, 2); c.location = (-.2, -.5, 0)
    fl = M.plain("flame", (1, .6, .2), emit=(1, .55, .15), strength=40)
    geo.ellipsoid("flame", (-.2, -.5, .15), (.009, .009, .024), fl, sub=1, seg=12)
    bpy.ops.object.light_add(type="POINT", location=(-.2, -.52, .16)); p = bpy.context.active_object; p.data.energy = 6; p.data.color = (1, .6, .3); p.data.shadow_soft_size = .01

def lights(face=False):
    bpy.ops.object.light_add(type="AREA", location=(-2.6, 0.2, 1.7)); k = bpy.context.active_object   # window key
    k.data.energy = 1150; k.data.size = 1.6; k.data.color = (1, .76, .52); k.rotation_euler = (math.radians(80), 0, math.radians(-75))
    bpy.ops.object.light_add(type="AREA", location=(2.2, -3.0, 1.9)); a = bpy.context.active_object
    a.data.energy = 16; a.data.size = 3; a.data.color = (.78, .85, 1); a.rotation_euler = (math.radians(70), 0, math.radians(35))
    bpy.ops.object.light_add(type="AREA", location=(0.8, 1.0, 2.2)); rm = bpy.context.active_object   # rim from behind
    rm.data.energy = 200; rm.data.size = 1.2; rm.data.color = (1, .8, .6); rm.rotation_euler = (math.radians(120), 0, math.radians(15))
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.40, .33, .27, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .07

def camera(loc, target, lens, fstop, focus):
    bpy.ops.object.camera_add(location=loc); c = bpy.context.active_object
    d = Vector(target) - Vector(loc); c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    c.data.lens = lens; c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop
    c.data.dof.focus_distance = (Vector(focus) - Vector(loc)).length
    bpy.context.scene.camera = c

def setup(w, h, samples):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    sc.cycles.max_bounces = 6; sc.cycles.use_adaptive_sampling = True
    try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    vt = [v.identifier for v in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
    sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
    try: sc.view_settings.look = "AgX - Medium High Contrast" if "AgX" in vt else "Medium High Contrast"
    except Exception: pass
    sc.view_settings.exposure = -0.85

CAST = [("chacha", -.88, .10, 12), ("ramesh", -.42, -.02, 8), ("padosan", .14, -.06, -22), ("beti", .62, .08, -14), ("doctor", 1.06, .14, -20)]

def cast():
    for n, x, y, yw in CAST: C.build(n, ox=x, oy=y, yaw=yw)

def render(path):
    bpy.context.scene.render.filepath = path; bpy.context.scene.render.image_settings.file_format = "PNG"
    t = time.time(); bpy.ops.render.render(write_still=True); return time.time() - t

def main(argv):
    import argparse
    p = argparse.ArgumentParser(); p.add_argument("--out", required=True); p.add_argument("--mode", default="lineup"); p.add_argument("--name", default="ramesh")
    p.add_argument("--w", type=int, default=1920); p.add_argument("--h", type=int, default=1080); p.add_argument("--samples", type=int, default=48)
    a = p.parse_args(argv)
    reset(); room(); lights(); props()
    if a.mode == "lineup":
        cast(); camera((.1, -3.9, .72), (.1, 0, .52), 48, 5.0, (-.1, 0, .6))
    else:
        turn = -26 if a.name == "padosan" else None
        r = C.build(a.name, 0, 0, yaw=0, turn=turn); bpy.context.view_layer.update()
        hp = bpy.data.objects[a.name + "_head"].matrix_world.translation
        camera((hp.x + .02, -.78, hp.z + .005), (hp.x, 0, hp.z - .01), 85, 3.6, (hp.x, hp.y - .085, hp.z))
    setup(a.w, a.h, a.samples); dt = render(a.out); print("RENDER_SECONDS", a.mode, a.name, round(dt, 1))

if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
