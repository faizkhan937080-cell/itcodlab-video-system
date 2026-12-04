"""Geometry helpers (bpy): skin-modifier skeleton bodies, tube meshes, baking, surface raycast."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

def link(o, parent=None):
    if o.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(o)
    if parent is not None: o.parent = parent
    return o

def mesh_obj(name, verts, faces, mat=None, smooth=True, parent=None, edges=()):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, list(edges), faces); me.update()
    o = bpy.data.objects.new(name, me); link(o, parent)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if mat: me.materials.append(mat)
    return o

def subsurf(o, lv=2):
    m = o.modifiers.new("sub", "SUBSURF"); m.levels = lv; m.render_levels = lv; return m

def bake(o):
    """Apply all modifiers into the mesh (keeps object, returns it)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data; o.modifiers.clear(); o.data = me
    me.materials.clear()
    for m in old.materials: me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    return o

def skin_body(name, pts, edges, radii, mat, parent=None, sub=2, root=0, smooth_branch=0.6):
    """Continuous mesh from skeleton: pts (x,y,z), edges, radii (rx,ry) per point."""
    me = bpy.data.meshes.new(name); me.from_pydata(pts, edges, []); 
    o = bpy.data.objects.new(name, me); link(o, parent)
    bpy.context.view_layer.objects.active = o
    sk = o.modifiers.new("skin", "SKIN"); sk.use_smooth_shade = True; sk.branch_smoothing = smooth_branch
    if not len(me.skin_vertices): bpy.ops.object.modifier_add(type="SKIN")
    d = me.skin_vertices[0].data
    for i, r in enumerate(radii): d[i].radius = r
    d[root].use_root = True
    if mat: me.materials.append(mat)
    if sub: subsurf(o, sub)
    return o

def tube_pts(path, radii, sides=10, notch=None, cap=True):
    """Return verts, faces for a tube along path (list of Vector) with radius list."""
    V, F = [], []
    n = len(path)
    for i, p in enumerate(path):
        t = (path[min(i+1, n-1)] - path[max(i-1, 0)]).normalized()
        a = Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))
        u = t.cross(a).normalized(); v = t.cross(u).normalized()
        r = radii[i]
        for k in range(sides):
            th = 2*math.pi*k/sides
            V.append(tuple(p + u*math.cos(th)*r + v*math.sin(th)*r))
    for i in range(n-1):
        for k in range(sides):
            a = i*sides + k; b = i*sides + (k+1) % sides
            F.append((a, b, b+sides, a+sides))
    if cap:
        for end, rev in ((0, True), (n-1, False)):
            c = len(V); V.append(tuple(path[end])); base = end*sides
            for k in range(sides):
                a = base + k; b = base + (k+1) % sides
                F.append((c, b, a) if rev else (c, a, b))
    return V, F

class Bag:
    """Accumulates many tubes into one mesh object."""
    def __init__(self): self.V, self.F = [], []
    def add(self, V, F):
        o = len(self.V); self.V += V; self.F += [tuple(i+o for i in f) for f in F]
    def tube(self, path, radii, sides=10): self.add(*tube_pts(path, radii, sides))
    def obj(self, name, mat, parent=None, sub=1):
        o = mesh_obj(name, self.V, self.F, mat, parent=parent)
        if sub: subsurf(o, sub)
        return o

def ellipsoid(name, loc, sc, mat, rot=(0, 0, 0), parent=None, sub=2, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg//2, radius=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    o.scale = sc; bpy.ops.object.transform_apply(location=False, scale=True, rotation=False)
    for p in o.data.polygons: p.use_smooth = True
    if mat: o.data.materials.append(mat)
    if sub: subsurf(o, sub)
    if parent: o.parent = parent
    return o

def surf_tree(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    verts = [o.matrix_world @ v.co for v in me.vertices]
    return BVHTree.FromPolygons(verts, [tuple(p.vertices) for p in me.polygons])

def front_y(tree, x, z, y0=-1.0, default=-.1):
    """y of head surface seen from the front at (x,z) (head local frame)."""
    h = tree.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0)), 3.0)
    return (h[0].y, h[1]) if h[0] is not None else (default, Vector((0, -1, 0)))

def fold_pass(o, amp, k, zlo, zhi, seed=1, hem=None, lat=1.0):
    """Displace mesh along normals with pleat folds: sin(k*x + noise(z)) * amp * mask(z)."""
    rnd = random.Random(seed); ph = [rnd.uniform(0, 6.28) for _ in range(6)]
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    for v in bm.verts:
        p = v.co; zt = (p.z - zlo)/max(1e-5, zhi - zlo)
        if zt < -.05 or zt > 1.05: continue
        m = max(0.0, 1 - zt)**1.3 * .8 + .2 if hem else .6
        th = math.atan2(p.y, p.x) if lat else 0
        f = math.sin(k*th + 1.3*math.sin(p.z*17 + ph[0]) + ph[1]) + .5*math.sin(k*1.9*th + p.z*23 + ph[2])
        g = .6*math.sin(p.z*38 + p.x*9 + ph[3]) * (1 if hem is None else .5)
        v.co += v.normal * amp * m * (f*.7 + g*.3 + 1.8)
    bm.to_mesh(me); bm.free(); me.update()
    return o
