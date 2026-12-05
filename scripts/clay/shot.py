"""Render shots of the clay reel: python -m scripts.clay.shot --ids 1,2 --out DIR [--w 720 --h 1280 --samples 28]. Frames A and B per shot (held key poses)."""
import bpy, math, sys, time
from mathutils import Vector
from . import scene as S, characters as C, reel

def head(n):
    bpy.context.view_layer.update(); return bpy.data.objects[n + "_head"].matrix_world.translation

def cam_for(sh, v):
    d = .012 * v   # frame B: tiny drift (stop-motion boil)
    k = sh["cam"]
    if k == "close":
        hp = head(sh["on"]); return (hp.x + .02 + d, -.78 + d, hp.z + .005), (hp.x, 0, hp.z - .01), 85, 3.6, (hp.x, hp.y - .085, hp.z)
    if k == "med":
        hp = head(sh["on"]); return (hp.x + .05 + d, -1.15 + d, hp.z - .15), (hp.x, 0, hp.z - .2), 55, 4.5, (hp.x, hp.y - .1, hp.z - .1)
    if k == "two":
        return (.0 + d, -1.5 + d, .72), (0, 0, .62), 40, 5.0, (0, 0, .62)
    return (.0 + d, -2.0 + d, .72), (0, 0, .58), 35, 6.0, (0, 0, .58)

def render_shot(sh, out, w, h, samples):
    for v in (0, 1):
        S.reset(); S.room(); S.lights(); S.props()
        for n, x, y, yaw, ex in sh["cast"]:
            ex = dict(ex or {})
            if v and "tilt" in ex: t = ex["tilt"]; ex["tilt"] = (t[0] + .03, t[1] - .02, t[2] + .03)
            C.build(n, ox=x, oy=y, yaw=(None if yaw is None else yaw + 2*v), ex=ex)
        loc, tg, lens, fs, fo = cam_for(sh, v)
        S.camera(loc, tg, lens, fs, fo); S.setup(w, h, samples)
        t0 = time.time(); S.render(f"{out}/shot{sh['id']:02d}_{'AB'[v]}.png"); print("SHOT", sh["id"], "AB"[v], round(time.time() - t0, 1), flush=True)

if __name__ == "__main__":
    import argparse
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(); p.add_argument("--ids", required=True); p.add_argument("--out", required=True)
    p.add_argument("--w", type=int, default=720); p.add_argument("--h", type=int, default=1280); p.add_argument("--samples", type=int, default=28)
    q = p.parse_args(a); ids = {int(i) for i in q.ids.split(",")}
    import os; os.makedirs(q.out, exist_ok=True)
    for sh in reel.SHOTS:
        if sh["id"] in ids: render_shot(sh, q.out, q.w, q.h, q.samples)
