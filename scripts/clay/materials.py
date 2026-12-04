"""Clay materials in code (Blender bpy): fingerprint ridges + smudge bump, warm subsurface, matte-satin."""
import bpy

def _in(n, *names):
    for k in names:
        if k in n.inputs:
            return n.inputs[k]

def clay(name, rgb, rough=0.55, ridge=90.0, smudge=14.0, bump=0.35, sss=0.12, tint=0.06, knife=0.0, satin=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # fingerprint ridges: distorted wave bands
    w = nt.nodes.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "DIAGONAL"
    w.inputs["Scale"].default_value = ridge; w.inputs["Distortion"].default_value = 5.0
    w.inputs["Detail"].default_value = 2.0; w.inputs["Detail Scale"].default_value = 1.2
    # smudges / dents
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = smudge
    n.inputs["Detail"].default_value = 8.0; n.inputs["Roughness"].default_value = 0.65
    v = nt.nodes.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = smudge * 2.2
    mix = nt.nodes.new("ShaderNodeMath"); mix.operation = "ADD"
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.6
    mix2 = nt.nodes.new("ShaderNodeMath"); mix2.operation = "ADD"
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.004
    for t in (w, n, v):
        nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
    nt.links.new(w.outputs["Fac"], mix.inputs[0]); nt.links.new(n.outputs["Fac"], mix.inputs[1])
    nt.links.new(v.outputs["Distance"], mul.inputs[0])
    nt.links.new(mix.outputs[0], mix2.inputs[0]); nt.links.new(mul.outputs[0], mix2.inputs[1])
    last = mix2.outputs[0]
    if knife:
        kv = nt.nodes.new("ShaderNodeTexVoronoi"); kv.feature = "DISTANCE_TO_EDGE"; kv.inputs["Scale"].default_value = 22
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = .03
        mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
        km = nt.nodes.new("ShaderNodeMath"); km.operation = "MULTIPLY"; km.inputs[1].default_value = knife
        ka = nt.nodes.new("ShaderNodeMath"); ka.operation = "ADD"
        nt.links.new(tc.outputs["Object"], kv.inputs["Vector"])
        nt.links.new(kv.outputs["Distance"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], km.inputs[0])
        nt.links.new(last, ka.inputs[0]); nt.links.new(km.outputs[0], ka.inputs[1]); last = ka.outputs[0]
    nt.links.new(last, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    # colour variation (smudgy hue shifts)
    cr = nt.nodes.new("ShaderNodeMix"); cr.data_type = "RGBA"
    cr.inputs["Factor"].default_value = tint * 3
    cr.inputs["A"].default_value = (*rgb, 1)
    cr.inputs["B"].default_value = (rgb[0] * .8, rgb[1] * .75, rgb[2] * .7, 1)
    nt.links.new(n.outputs["Fac"], cr.inputs["Factor"])
    nt.links.new(cr.outputs["Result"], b.inputs["Base Color"])
    rv = nt.nodes.new("ShaderNodeMapRange"); rv.inputs["To Min"].default_value = max(.05, rough - .1 - satin); rv.inputs["To Max"].default_value = rough + .12
    nt.links.new(n.outputs["Fac"], rv.inputs["Value"]); nt.links.new(rv.outputs["Result"], b.inputs["Roughness"])
    s = _in(b, "Subsurface Weight", "Subsurface")
    if s is not None: s.default_value = sss
    r = _in(b, "Subsurface Radius")
    if r is not None: r.default_value = (1.0, 0.35, 0.2)
    sp = _in(b, "Specular IOR Level", "Specular"); 
    if sp is not None: sp.default_value = 0.35
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return m

def plain(name, rgb, rough=0.5, emit=None, strength=1.0, bump=0.0, scale=40.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = strength
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 10
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def eyeball(name="eyewhite"):
    return plain(name, (0.86, 0.82, 0.68), rough=0.28)

def bead(name="bead"):
    return plain(name, (0.01, 0.01, 0.01), rough=0.15)


def set_for(name, skin, skin_dark=None):
    """Material set for a face/head build."""
    sd = skin_dark or tuple(c*.72 for c in skin)
    return dict(
        skin=clay(name+"_skin", skin, rough=.58, ridge=240, smudge=9, bump=.10, sss=.04, knife=.5),
        skin2=clay(name+"_crease", sd, rough=.6, ridge=200, smudge=8, bump=.1, sss=.05),
        nose=clay(name+"_nose", tuple(min(1, c*1.04) for c in skin), rough=.42, ridge=260, smudge=9, bump=.09, sss=.12, satin=.1),
        dark=plain(name+"_dark", (.02, .008, .008), rough=.5),
        mouth=plain(name+"_mouth", (.05, .012, .012), rough=.45),
        eyew=plain(name+"_eyew", (.88, .84, .70), rough=.30, bump=.05, scale=60),
        bead=bead(name+"_bead"),
    )
