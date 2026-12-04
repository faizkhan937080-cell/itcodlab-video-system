"""Cloth ribbons (saree pallu, shawl) with pleats, collars, lapels, props."""
import bpy, math
from mathutils import Vector
from . import geo
def V(*a): return Vector(a[0] if len(a) == 1 else a)

def interp(tab, z):
    if z <= tab[0][0]: return tab[0][1]
    for (z0, a), (z1, b) in zip(tab, tab[1:]):
        if z <= z1: return a + (b-a)*(z-z0)/(z1-z0)
    return tab[-1][1]
RX = [(.4, .125), (.5, .12), (.58, .105), (.68, .127), (.745, .12), (.8, .05)]
RY = [(.4, .09), (.5, .085), (.58, .078), (.68, .087), (.745, .078), (.8, .04)]
def on_body(theta_deg, z, k=1.1, st=0.0):
    t = math.radians(theta_deg)
    return V(interp(RX, z)*math.sin(t)*k, -interp(RY, z)*math.cos(t)*k + st*max(0, z-.4), z)

def ribbon(name, pts, width, mat, parent, pleats=5, amp=.01, thick=.005, nu=14, nv=3, widths=None, seed=1, mid_amp=None):
    """pts: list of Vector path (smooth through Catmull-Rom). Surface with accordion pleats across width."""
    # resample
    N = 60; path = []
    for i in range(N):
        f = i/(N-1)*(len(pts)-1); j = min(int(f), len(pts)-2); u = f - j
        p0, p1, p2, p3 = pts[max(j-1, 0)], pts[j], pts[j+1], pts[min(j+2, len(pts)-1)]
        path.append(.5*((2*p1) + (-p0+p2)*u + (2*p0-5*p1+4*p2-p3)*u*u + (-p0+3*p1-3*p2+p3)*u**3))
    Vv, F = [], []
    M_ = 22
    for i, p in enumerate(path):
        t = (path[min(i+1, N-1)] - path[max(i-1, 0)]).normalized()
        out = V(p.x, p.y, 0).normalized() if (p.x or p.y) else V(0, -1, 0)
        side = t.cross(out).normalized(); nrm = side.cross(t).normalized()
        w = width*(widths(i/(N-1)) if widths else 1)
        for j in range(M_):
            u = j/(M_-1) - .5
            a = amp*math.sin(u*2*math.pi*pleats)*(1 if mid_amp is None else mid_amp(i/(N-1)))
            a += .0025*math.sin(i*.9 + j*1.7 + seed)
            Vv.append(tuple(p + side*u*w + nrm*a))
    for i in range(N-1):
        for j in range(M_-1):
            a = i*M_ + j; F.append((a, a+1, a+M_+1, a+M_))
    o = geo.mesh_obj(name, Vv, F, mat, parent=parent)
    s = o.modifiers.new("sol", "SOLIDIFY"); s.thickness = thick; s.offset = 0
    geo.subsurf(o, 1)
    return o

def collar(z, r, mat, parent, minor=.011, y=0):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=minor, location=(0, y, z), major_segments=40, minor_segments=14)
    t = bpy.context.active_object; t.parent = parent; t.data.materials.append(mat); geo.subsurf(t, 1)
    for p in t.data.polygons: p.use_smooth = True
    return t

def box(name, loc, size, rot, mat, parent, bevel=.004):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.active_object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(location=False, scale=True)
    b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3
    geo.subsurf(o, 1); o.data.materials.append(mat); o.parent = parent
    for p in o.data.polygons: p.use_smooth = True
    return o

def bottle(loc, mat, parent, h=.15, r=.03):
    bg = geo.Bag(); prof = [(0, .0), (r*.95, .0), (r, .01), (r, h*.55), (r*.7, h*.7), (r*.38, h*.82), (r*.36, h*.98), (r*.45, h*1.0), (0, h*1.0)]
    path = [V(0, 0, p[1]) for p in prof]; rs = [max(p[0], .001) for p in prof]
    bg.tube(path, rs, 20); o = bg.obj("bottle", mat, parent, 2); o.location = loc; return o
