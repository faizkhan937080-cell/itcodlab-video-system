"""Hair: scalp cap from head mesh, hand-rolled coils (with notches + hole ends), bun, braid, moustache."""
import bpy, bmesh, math, random
from mathutils import Vector
from . import geo
def V(*a): return Vector(a[0] if len(a) == 1 else a)

def cap(head, mat, parent, zfun, thick=.006, name="hair"):
    """Duplicate head faces above hairline zfun(x,y) (head local), offset outward."""
    me = head.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    kill = [f for f in bm.faces if f.calc_center_median().z < zfun(f.calc_center_median().x, f.calc_center_median().y)]
    bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY")
    bm.to_mesh(me); bm.free()
    me.materials.clear(); o = bpy.data.objects.new(name, me); geo.link(o, parent); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True; p.material_index = 0
    s = o.modifiers.new("sol", "SOLIDIFY"); s.thickness = thick; s.offset = 1
    geo.subsurf(o, 1)
    return o

def coils(head, mats_bag, hole_mat, parent, zfun, n=230, seed=5, rad=.0088, length=(.024, .040), front_free=.0):
    rnd = random.Random(seed); me = head.data
    cands = [(v.co.copy(), v.normal.copy()) for v in me.vertices if v.co.z > zfun(v.co.x, v.co.y) + .004]
    rnd.shuffle(cands); cands.sort(key=lambda c: c[0].z + rnd.uniform(0, .05))
    bags = [geo.Bag() for _ in mats_bag]; hb = geo.Bag(); placed = []
    for co, nm in cands:
        if len(placed) >= n: break
        if co.y < -.045 and co.z < .052: continue
        if any((co-q).length < .0125 for q in placed): continue
        placed.append(co)
        d = (nm + V((rnd.uniform(-.55, .55), rnd.uniform(-.55, .55), rnd.uniform(-.3, .6)))).normalized()
        L = rnd.uniform(*length); bend = V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.3, 1))).normalized()*rnd.uniform(.2, .7)
        p0 = co - nm*.003
        path = [p0 + (d*(L*i/5)) + bend*(L*i/5)**2*14 for i in range(6)]
        notch = rnd.choice((.35, .55, .7)); r0 = rad*rnd.uniform(.88, 1.1)
        rs = [r0*(1 - .28*math.exp(-((i/5-notch)/.06)**2)) * (1 if i < 5 else .95) for i in range(6)]
        rs[0] *= .9
        b = rnd.randrange(len(bags)); bags[b].tube(path, rs, 9)
        tdir = (path[5]-path[4]).normalized()
        hb.tube([path[5] - tdir*.002, path[5] + tdir*.0006], [r0*.36, r0*.36], 8)
    for i, bg in enumerate(bags): bg.obj("coils%d" % i, mats_bag[i], parent, 1)
    hb.obj("coilholes", hole_mat, parent, 0)
    return len(placed)

def bun(c, r, mat, parent, rings=4):
    geo.ellipsoid("bun", tuple(c), (r, r*.95, r*.85), mat, parent=parent, sub=2, seg=32)
    for i in range(rings):
        bpy.ops.mesh.primitive_torus_add(major_radius=r*(.86 - .06*abs(i-1.5)), minor_radius=r*.1, location=tuple(V(c) + V(0, 0, (i-1.5)*r*.28)), rotation=(math.radians(76), 0, math.radians(25+i*14)))
        t = bpy.context.active_object; t.parent = parent; t.data.materials.append(mat); geo.subsurf(t, 1)
        for p in t.data.polygons: p.use_smooth = True

def braid(path, mat, parent, n=24, r0=.021):
    pts = []
    # resample the path
    def at(t):
        f = t*(len(path)-1); i = min(int(f), len(path)-2); u = f - i
        return V(path[i])*(1-u) + V(path[i+1])*u
    for k in range(n):
        t = k/(n-1); p = at(t); q = at(min(1, t+.02)); d = (q-p).normalized()
        r = r0*(1 - .45*t)
        side = d.cross(V(0, 1, 0)).normalized() if abs(d.y) < .9 else V(1, 0, 0)
        s = 1 if k % 2 == 0 else -1
        rot = V(0, 0, 0)
        o = geo.ellipsoid("braid", tuple(p + side*r*.3*s), (r*.82, r*.8, r*1.15), mat, parent=parent, sub=1, seg=16)
        z = d.to_track_quat("Z", "Y").to_euler(); o.rotation_euler = (z.x + s*.0, z.y + s*.5, z.z)
    # tie
    geo.ellipsoid("tie", tuple(at(1.0)), (r0*.7, r0*.7, r0*.4), mat, parent=parent, sub=1, seg=16)

def moustache(tree, mat, parent, zn=-.036, w=.05, th=.0125):
    bg = geo.Bag()
    for sx in (-1, 1):
        path = []
        for i in range(10):
            t = i/9; x = sx*(.004 + w*t); z = zn - .004 - .014*math.sin(t*2.4) + .006*t**3
            y, _ = geo.front_y(tree, x, z); path.append(V((x, y - th*.55*(1-.3*t), z)))
        bg.tube(path, [th*(1 - .6*(i/9)**1.5)*(1 if i else .8) for i in range(10)], 9)
    return bg.obj("moustache", mat, parent, 1)
