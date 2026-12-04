"""Continuous skin-modifier body (spine+limbs+hands+feet), posed by skeleton joints, plus clothing shells."""
import bpy, math
from mathutils import Vector
from . import geo
from . import materials as M

def V(*a): return Vector(a[0] if len(a) == 1 else a)
def rot_toward(d, n, a):
    """direction d bent by angle a toward unit n."""
    return (d*math.cos(a) + n*math.sin(a)).normalized()

class Skel:
    def __init__(self): self.p, self.r, self.e, self.n = [], [], [], {}
    def add(self, name, pos, r, parent=None):
        i = len(self.p); self.p.append(tuple(pos)); self.r.append(r if isinstance(r, tuple) else (r, r)); self.n[name] = i
        if parent is not None: self.e.append((self.n[parent], i))
        return V(pos)

FL = [.024, .019, .016]
def hand(sk, pre, wname, w, d, pn, side, curls, thumb=(.7, .5), spread=.0, scale=1.0, point=None):
    """Chunky 4 fingers + thumb. d finger dir, pn palm normal (curl dir), side=+-1 thumb side."""
    d = V(d).normalized(); pn = (V(pn) - d*V(pn).dot(d)).normalized(); s = d.cross(pn) * side
    pc = w + d*.024*scale
    sk.add(pre+"palm", pc, (.026*scale, .02*scale), wname)
    for i in range(4):
        off = (i-1.5)*.0185*scale
        fd = (d + s*(-(i-1.5))*spread).normalized()
        pos = pc + d*.02*scale + s*(-off)*(-1) * 0 + (-s)*(i-1.5)*.0185*scale
        prev = pre+"palm"; nm = pre+f"k{i}"
        sk.add(nm, pos, .0105*scale, prev); prev = nm
        a = 0; cur = pos
        cs = curls[i] if not (point and i == 0) else (0, 0, 0)
        for j in range(3):
            a += cs[j]; dj = rot_toward(fd, pn, a)
            L = FL[j]*scale*(.82 if i == 3 else 1.0)*(1.1 if i == 1 or i == 2 else 1.0)
            cur = cur + dj*L; nm2 = pre+f"f{i}{j}"
            sk.add(nm2, cur, (.0098 - .0013*j)*scale, prev); prev = nm2
    # thumb
    ts = -s
    tb = w + d*.012*scale + ts*-.0*scale + (s*-1)*.0*scale
    tb = w + d*.014*scale + s*.022*scale
    sk.add(pre+"t0", tb, .0125*scale, wname)
    out, curl = thumb; td = (d*math.cos(out) + s*math.sin(out)); td = rot_toward(td.normalized(), pn, curl)
    p1 = tb + td*.026*scale; sk.add(pre+"t1", p1, .0115*scale, pre+"t0")
    td2 = rot_toward(td, pn, curl*.8); p2 = p1 + td2*.024*scale; sk.add(pre+"t2", p2, .010*scale, pre+"t1")

def build_skin(name, S, P, mat, parent):
    """S = spec, P = pose dict. Returns (skin object, joints dict)."""
    sk = Skel(); b = P.get("lean", (0, 0)); hx = P.get("hipshift", 0)
    st = S.get("stoop", 0); bel = S.get("belly", 0)
    def sp(z, y=0, x=0): return (x + hx*(1-(z/.77)) + b[0]*z, y + st*max(0, z-.4) + b[1]*z, z)
    sk.add("pelvis", sp(.47), (.10, .068))
    sk.add("waist", sp(.58, -bel*.5), (.088, .062+bel*.5), "pelvis")
    sk.add("chest", sp(.68, -.004), (.108, .072), "waist")
    sk.add("upper", sp(.715), (.088, .056), "chest")
    sk.add("neckb", sp(.785, st), (.046, .046), "upper")
    sk.add("neckt", sp(.85, st*1.2, 0), (.040, .040), "neckb")
    tilt = P.get("shoulder_tilt", 0)
    for sx in (-1, 1):
        k = "R" if sx > 0 else "L"
        sh = V((.150*sx, st*.6, .742 + tilt*sx))
        arm = P["arm"+k]
        sk.add("sh"+k, sh, .040, "upper")
        sk.add("el"+k, arm["el"], .030, "sh"+k)
        sk.add("wr"+k, arm["wr"], .021, "el"+k)
        h = arm["hand"]
        hand(sk, k, "wr"+k, V(arm["wr"]), h["d"], h["pn"], h.get("side", sx), h["curl"], h.get("thumb", (.7, .5)), h.get("spread", .05), point=h.get("point"))
        # legs
        lg = P.get("leg"+k, {})
        hip = V((.052*sx + hx*.5, 0, .452)); kn = V(lg.get("kn", (.058*sx, -.012, .25))); an = V(lg.get("an", (.057*sx, 0, .05)))
        sk.add("hip"+k, hip, .056, "pelvis")
        sk.add("kn"+k, kn, .042, "hip"+k)
        sk.add("an"+k, an, .031, "kn"+k)
        ft = V(lg.get("toe", (an.x+.006*sx*0, an.y-.085, .024)))
        sk.add("ball"+k, (an.x, an.y-.055, .03), (.031, .022), "an"+k)
        sk.add("toe"+k, ft, (.028, .018), "ball"+k)
    o = geo.skin_body(name, sk.p, sk.e, sk.r, mat, parent, sub=2)
    # shoes done separately
    return o, sk

def shell(name, pts, edges, radii, mat, parent, folds=None, sub=2):
    o = geo.skin_body(name, pts, edges, radii, mat, parent, sub=sub)
    geo.bake(o)
    if folds: geo.fold_pass(o, **folds)
    return o

def sleeve_pts(arm, frac_end, rad0, rad1):
    """points along shoulder->elbow->wrist up to frac_end of the arm (0..1)"""
    return arm

def garment(name, S, P, mat, parent):
    """Clothing shell: torso+hem+sleeves following the posed arm joints."""
    kind = S["kind"]; st = S.get("stoop", 0); hx = P.get("hipshift", 0); b = P.get("lean", (0, 0)); bel = S.get("belly", 0)
    pts, ed, rad = [], [], []
    def add(pos, r, par=None):
        pts.append(tuple(pos)); rad.append(r if isinstance(r, tuple) else (r, r))
        if par is not None: ed.append((par, len(pts)-1))
        return len(pts)-1
    def sp(z, y=0): return (hx*(1-(z/.77)) + b[0]*z, y + st*max(0, z-.4) + b[1]*z, z)
    hem = S["hem"]
    flare = S.get("flare", 1.0)
    q = 1.22
    hm = add(sp(hem-.04), ((.118*flare + .02)*q, (.085*flare + .018)*q))
    hm2 = add(sp(hem+.02), ((.118*flare + .02)*q, (.085*flare + .018)*q), hm)
    pel = add(sp(.50), (.118*q, .085*q), hm2)
    wa = add(sp(.58, -bel*.5), (.100*q, (.074 + bel*.5)*q), pel)
    ch = add(sp(.68, -.004), (.121*q, .083*q), wa)
    up = add(sp(.74), (.104*q, .068*q), ch)
    tilt = P.get("shoulder_tilt", 0)
    for sx in (-1, 1):
        k = "R" if sx > 0 else "L"; arm = P["arm"+k]
        sh = add((.150*sx, st*.6, .758 + tilt*sx), .068, up)
        end = S.get("sleeve", .5)
        el = V(arm["el"]); wr = V(arm["wr"]); shv = V((.150*sx, st*.6, .757+tilt*sx))
        if end > 0:
            if end <= .5:
                tip = shv + (el - shv)*(end*2)
                add(tip, .056 + .006*end*2, sh)
            else:
                e = add(el, .050, sh)
                tip = el + (wr - el)*((end-.5)*2*.97)
                add(tip, .042 + .005, e)
    o = geo.skin_body(name, pts, ed, rad, mat, parent, sub=2, root=0)
    geo.bake(o)
    geo.fold_pass(o, amp=S.get("fold", .0045), k=S.get("fk", 7), zlo=hem-.04, zhi=.7, seed=S.get("seed", 3), hem=True)
    return o

def legs_shell(name, S, P, mat, parent, cuff=.0, tight=False):
    pts, ed, rad = [(0, 0, .47)], [], [(.098, .07)]
    for sx in (-1, 1):
        k = "R" if sx > 0 else "L"; lg = P.get("leg"+k, {})
        hx = P.get("hipshift", 0)
        h = len(pts); pts.append((.040*sx+hx*.5, 0, .43)); rad.append((.056, .056)); ed.append((0, h))
        kn = lg.get("kn", (.058*sx, -.012, .25)); an = lg.get("an", (.057*sx, 0, .05))
        r1, r2, r3 = (.056, .048, .045) if tight else (.07, .064, .06)
        kk = len(pts); pts.append(tuple(kn)); rad.append((r1, r1)); ed.append((h, kk))
        a = len(pts); pts.append((an[0], an[1], an[2]+.012)); rad.append((r3+cuff, r3+cuff)); ed.append((kk, a))
    o = geo.skin_body(name, pts, ed, rad, mat, parent, sub=2); geo.bake(o)
    geo.fold_pass(o, amp=.0028, k=5, zlo=.04, zhi=.44, seed=7, hem=True)
    return o

def shoes(S, P, mat, mat2, parent):
    for sx in (-1, 1):
        k = "R" if sx > 0 else "L"; lg = P.get("leg"+k, {})
        an = lg.get("an", (.057*sx, 0, .05)); yaw = lg.get("yaw", 0)
        c = (an[0], an[1]-.045, .012)
        geo.ellipsoid("sole"+k, c, (.036, .098, .012), mat, rot=(0, 0, yaw), parent=parent, sub=2)
        # strap over foot
        bpy.ops.mesh.primitive_torus_add(major_radius=.034, minor_radius=.0065, location=(an[0], an[1]-.05, .028), rotation=(math.pi/2, 0, 0))
        t = bpy.context.active_object; t.scale = (1, 1.0, .75); t.parent = parent
        t.data.materials.append(mat2); geo.subsurf(t, 1)
        for p_ in t.data.polygons: p_.use_smooth = True
