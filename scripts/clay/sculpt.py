"""Head sculpt: deformed icosphere + features attached by raycast (eyes, lids, nose, mouth, brows, ears, wrinkles)."""
import bpy, bmesh, math
from mathutils import Vector
from . import geo
from . import materials as M

def V(*a): return Vector(a[0] if len(a) == 1 else a)
def G(x, z, cx, cz, sx, sz): return math.exp(-(((x-cx)/sx)**2 + ((z-cz)/sz)**2))
def segd(px, pz, x1, z1, x2, z2):
    dx, dz = x2-x1, z2-z1; t = max(0, min(1, ((px-x1)*dx + (pz-z1)*dz)/(dx*dx+dz*dz+1e-9)))
    return math.hypot(px-x1-t*dx, pz-z1-t*dz)

def head_mesh(H, mat, parent):
    a, b, c = H["abc"]
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    jaw, sq = H.get("jaw", .3), H.get("square", 0)
    for v in bm.verts:
        u = v.co.copy(); zl = max(0, -u.z)
        p = 2 + sq*2.2*zl + H.get("sqtop", 0)*max(0, u.z)
        n = (abs(u.x)**p + abs(u.y)**p + abs(u.z)**p)**(1/p); u = u/n
        sx = 1 - jaw*zl**1.6 * (1 - .6*sq)
        pos = V((u.x*a*sx, u.y*b, u.z*c))
        if u.y > 0: pos.y *= H.get("back", 1.0)
        # features (front only)
        fr = max(0, min(1, -u.y*1.3 - .1)); x = pos.x; z = pos.z; ax = abs(x)
        d = 0.0
        d += H.get("cheek", 0)*G(ax, z, .045, -.03, .028, .03)
        d += H.get("brow", .004)*G(ax, z, .036, .036, .04, .011)*1.0
        d += H.get("brow", .004)*G(ax, z, 0, .034, .02, .012)
        d += H.get("forehead", 0)*G(x, z, 0, .075, .06, .03)
        d -= .004*G(ax, z, .035, .012, .033, .029)        # eye socket seat
        d += H.get("bags", .005)*G(ax, z, .036, -.027, .028, .009)
        d += H.get("chin", .004)*G(x, z, 0, -.088, .02, .014)
        d += H.get("jowl", 0)*G(ax, z, .05, -.06, .02, .02)
        d -= H.get("hollow", 0)*G(ax, z, .05, -.035, .018, .03)
        d += H.get("mouthpad", .003)*G(ax, z, .018, -.052, .022, .014)
        for (x1, z1, x2, z2, w, dp) in H.get("grooves", []):   # mirrored line grooves
            d -= dp*math.exp(-(segd(ax, z, x1, z1, x2, z2)/w)**2)
        pos += u.normalized() * d * fr
        v.co = pos
    bm.normal_update()
    me = bpy.data.meshes.new("head"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new("head", me); geo.link(o, parent); me.materials.append(mat)
    return o

def nose(H, tree, mats, parent):
    N = H["nose"]; z0, zt = N["z0"], N["zt"]; L = N["len"]; w0, w1 = N["w0"], N["w1"]
    y0, _ = geo.front_y(tree, 0, z0); yt, _ = geo.front_y(tree, 0, zt)
    pr = N["prot"]
    pts = [(0, y0-.004, z0), (0, (y0+yt)/2 - pr*.5, (z0+zt)/2), (0, yt - pr, zt + .004)]
    rad = [(w0, .0075), ((w0+w1)/2, .0105), (w1, .0135)]
    pts += [(w1*.8, yt - pr*.6, zt - .002), (-w1*.8, yt - pr*.6, zt - .002)]
    rad += [(.0095, .008), (.0095, .008)]
    ed = [(0, 1), (1, 2), (2, 3), (2, 4)]
    o = geo.skin_body("nose", pts, ed, rad, mats["nose"], parent, sub=2, root=0)
    # nostrils
    for sx in (-1, 1):
        geo.ellipsoid("nostril", (sx*w1*.5, yt - pr*.6, zt - .0025), (.0042, .0035, .003), mats["dark"], parent=parent, sub=1, seg=12)
    return yt - pr

def mouth(H, tree, mats, parent):
    Mo = H["mouth"]; zm = Mo["z"]; w = Mo["w"]; sm = Mo.get("smile", 0)
    bag, lip, up = geo.Bag(), geo.Bag(), geo.Bag()
    n = 14
    def line(zoff, rr, ys=-.001):
        path = []
        for i in range(n):
            x = -w + 2*w*i/(n-1); z = zm + zoff + sm*(x/w)**2*.012 + Mo.get("skew", 0)*x
            y, _ = geo.front_y(tree, x, z); path.append(V((x, y + ys, z)))
        return path
    rd = lambda taper: [taper*(1 - .75*abs(2*i/(n-1)-1)**2) for i in range(n)]
    bag.tube(line(0, 0, .002), [.0023*r for r in [1]*n], 6)
    lip.tube(line(.0045, 0, .0012), [r for r in rd(Mo.get("up", .0042))], 8)
    lip.tube(line(-.0055, 0, .0012), [r for r in rd(Mo.get("lo", .0052))], 8)
    bag.obj("mouth", mats["mouth"], parent, sub=0); lip.obj("lips", mats["skin"], parent, sub=1)

def ears(H, mats, parent):
    a = H["abc"][0]; e = H.get("ear", (.011, .02, .031))
    for sx in (-1, 1):
        geo.ellipsoid("ear", (sx*(a*.99), .008, -.004), (e[0], e[1], e[2]), mats["skin"], rot=(0, 0, sx*.25), parent=parent, sub=2, seg=24)
        geo.ellipsoid("earin", (sx*(a*.99+.0045), .003, -.004), (e[0]*.55, e[1]*.55, e[2]*.62), mats["skin"], rot=(0, 0, sx*.25), parent=parent, sub=1, seg=16)

def eyes(H, tree, mats, parent):
    E = H["eye"]; r = E["r"]; ex = E["x"]; ez = E["z"]; dr = E["droop"]; slope = E.get("slope", 0)
    look = E.get("look", (0, 0))
    out = {}
    for sx in (-1, 1):
        ys, _ = geo.front_y(tree, ex*sx, ez)
        c = V((ex*sx, ys + r*.52, ez))
        geo.ellipsoid("eye", tuple(c), (r, r, r), mats["eyew"], parent=parent, sub=2, seg=40)
        # pupil bead
        ld = V((look[0], -1, look[1])).normalized()
        geo.ellipsoid("pupil", tuple(c + ld*r*.93), (r*.24, r*.18, r*.24), mats["bead"], parent=parent, sub=2, seg=16)
        # upper lid shell
        Rl = r*1.09; edge = Rl*(.78 - .95*dr)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=72, v_segments=40, radius=Rl)
        bm.verts.ensure_lookup_table()
        nrm = V(slope*sx, 0, 1).normalized()
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, edge), plane_no=tuple(nrm), clear_inner=True)
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, Rl*.15, 0), plane_no=(0, 1, 0), clear_outer=True)
        me = bpy.data.meshes.new("lid"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("lid", me); geo.link(o, parent); o.location = c; me.materials.append(mats["skin"])
        for p in me.polygons: p.use_smooth = True
        s = o.modifiers.new("sol", "SOLIDIFY"); s.thickness = r*.2; s.offset = 1
        geo.subsurf(o, 2)
        # lid roll + crease lines + lower lid
        def arc(zf, rad, a0=-78, a1=78, rr=1.0, sl=0.0):
            pts = []
            for i in range(17):
                t = math.radians(a0 + (a1-a0)*i/16); z = Rl*zf
                q = max(1e-4, Rl*Rl - z*z); x = math.sin(t)*math.sqrt(q); y = -math.cos(t)*math.sqrt(q)*.97
                pts.append(c + V((x, y, z + slope*x*sx*-1*sl)))
            bg = geo.Bag(); bg.tube(pts, [rad*(1 - .5*abs(i/8-1)**2) for i in range(17)], 8); return bg
        zf = edge/Rl
        arc(zf, r*.085, -70, 70, sl=1).obj("roll", mats["skin"], parent, 1)
        for k, dz in enumerate((.20, .36)):
            arc(min(.97, zf + dz*(1 + k*.5)), r*.03, -55 + k*8, 55 - k*8, sl=1).obj("crease", mats["skin2"], parent, 1)
        # lower lid
        arc(-.64, r*.05, -52, 52).obj("lower", mats["skin"], parent, 1)
        geo.ellipsoid("bag", tuple(c + V(0, r*.05, -r*.9)), (r*.85, r*.5, r*.22), mats["skin"], parent=parent, sub=2, seg=20)
        out[sx] = c
    return out

def brows(H, tree, mats, parent):
    B = H["browc"]; z0 = B["z"]; x0, x1 = B["x0"], B["x1"]; arch = B.get("arch", 0); sl = B.get("slope", 0); th = B.get("th", .0075); n = B.get("n", 9)
    for sx in (-1, 1):
        for i in range(n):
            t = i/(n-1); x = x0 + (x1-x0)*t
            z = z0 + sl*t + arch*math.sin(math.pi*t) * 1.0
            y, _ = geo.front_y(tree, x*sx, z)
            tk = th*(1.05 - .35*t**2)
            ang = math.radians(32)*sx
            geo.ellipsoid("brow", (x*sx, y - tk*.45, z), ((x1-x0)/n*.95 + .004, tk*.9, tk), mats["brow"], rot=(0, ang, math.radians(-18*sx)), parent=parent, sub=1, seg=14)

def build_head(H, mats, parent):
    ho = head_mesh(H, mats["skin"], parent)
    tree = geo.surf_tree(ho)
    ears(H, mats, parent); nose(H, tree, mats, parent); mouth(H, tree, mats, parent)
    eyes(H, tree, mats, parent); brows(H, tree, mats, parent)
    return ho, tree
