"""Five claymation characters: sculpted heads, continuous skin-modifier bodies, clothing shells, hair, props."""
import bpy, math, random
from mathutils import Vector
from . import geo, body, sculpt, hair, cloth
from . import materials as M
def V(*a): return Vector(a[0] if len(a) == 1 else a)

HANG_L = dict(d=(0, -.12, -1), pn=(.7, -.4, 0), curl=[(.25, .45, .3), (.3, .5, .35), (.35, .5, .4), (.4, .5, .4)], side=1, thumb=(.5, .3))
HANG_R = dict(d=(0, -.12, -1), pn=(-.7, -.4, 0), curl=[(.25, .45, .3), (.3, .5, .35), (.35, .5, .4), (.4, .5, .4)], side=-1, thumb=(.5, .3))
def arm(el, wr, hand): return dict(el=el, wr=wr, hand=hand)

SPECS = {
 "ramesh": dict(h=1.0, skin=(.50, .19, .07), kind="kurta", cloth=(.30, .33, .12), hem=.28, sleeve=.3, flare=1.05, belly=.012, pants=(.09, .09, .10), seed=3,
    hair="coil", hairc=[(.02, .02, .025), (.42, .43, .47)], brow=(.04, .03, .03), shoe=(.30, .17, .09), yaw=14, head=dict(tilt=(.10, -.08, .16)),
    H=dict(abc=(.078, .088, .114), jaw=.38, square=0, cheek=-.002, hollow=.003, bags=.007, chin=.003, forehead=.003, brow=.005,
           grooves=[(.014, .066, .05, .068, .005, .0018), (.012, .052, .045, .056, .005, .0014), (.036, -.01, .052, -.05, .006, .0025)],
           eye=dict(r=.034, x=.036, z=.012, droop=.62, slope=.35, look=(.2, -.05)),
           nose=dict(z0=.028, zt=-.028, len=.06, w0=.008, w1=.0165, prot=.034),
           mouth=dict(z=-.055, w=.026, smile=-.2, up=.0038, lo=.0048),
           browc=dict(z=.058, x0=.011, x1=.062, slope=-.008, arch=.004, th=.0085)),
    pose=dict(hipshift=.012, shoulder_tilt=.01, lean=(-.01, 0),
      armR=arm((.255, -.03, .66), (.145, -.085, .80), dict(d=(-.45, -.15, .9), pn=(-.9, .35, 0), curl=[(.4, .5, .4), (.45, .55, .4), (.5, .55, .4), (.5, .6, .4)], side=1, thumb=(.8, .3), spread=.04)),
      armL=arm((-.175, .0, .615), (-.17, -.035, .465), HANG_L), legL=dict(), legR=dict(an=(.06, -.01, .05)))),
 "padosan": dict(h=.93, skin=(.60, .31, .09), kind="saree", cloth=(.20, .42, .46), drape=(.88, .83, .64), hem=.045, flare=1.5, sleeve=.16, hair="bun", hairc=[(.025, .02, .025)], brow=(.03, .02, .02), seed=5, shoe=(.30, .17, .09),
    yaw=-48, head=dict(tilt=(0, .06, -.05)),
    H=dict(abc=(.090, .092, .098), jaw=.12, square=0, cheek=.007, bags=.004, chin=.002, mouthpad=.005, brow=.004,
           grooves=[(.03, -.032, .045, -.058, .006, .0015)],
           eye=dict(r=.034, x=.038, z=.012, droop=.45, slope=0.0, look=(-.55, 0)),
           nose=dict(z0=.026, zt=-.026, len=.05, w0=.0085, w1=.0155, prot=.024),
           mouth=dict(z=-.052, w=.027, smile=.9, up=.0042, lo=.0056),
           browc=dict(z=.060, x0=.012, x1=.064, slope=-.002, arch=.012, th=.0085)),
    pose=dict(hipshift=-.008, shoulder_tilt=-.01, lean=(.01, 0),
      armL=arm((-.2, -.06, .645), (-.335, -.145, .71), dict(d=(-1, -.28, .04), pn=(0, 0, -1), curl=[(0, 0, 0), (.9, 1.0, .8), (.9, 1.0, .8), (1, 1, .8)], side=-1, thumb=(.5, .8), point=True)),
      armR=arm((.22, .02, .62), (.14, -.075, .53), dict(d=(-.5, -.3, -.8), pn=(0, .6, .4), curl=[(.4, .5, .4)]*4, side=1, thumb=(.6, .4))), legL=dict(), legR=dict())),
 "chacha": dict(h=.90, skin=(.34, .18, .085), kind="kurta", cloth=(.84, .78, .60), shawl=(.78, .56, .12), hem=.22, sleeve=.95, flare=1.0, stoop=.05, belly=.02, pants=(.82, .76, .58), seed=8,
    hair="smooth", hairc=[(.56, .56, .60)], brow=(.5, .5, .53), shoe=(.22, .14, .08), yaw=-8, head=dict(tilt=(.14, .04, .02)),
    H=dict(abc=(.082, .088, .105), jaw=.34, square=.2, cheek=.002, hollow=.002, bags=.008, jowl=.006, chin=.004, forehead=.002, brow=.007, mouthpad=.004,
           grooves=[(.0, .068, .05, .070, .0045, .002), (.0, .056, .05, .058, .0045, .0017), (.0, .044, .045, .046, .0045, .0013),
                    (.050, .028, .070, .044, .004, .0016), (.050, .020, .072, .026, .004, .0014), (.050, .010, .068, .004, .004, .0013),
                    (.030, -.018, .05, -.058, .006, .0028), (.012, -.07, .004, -.075, .005, .0016)],
           eye=dict(r=.033, x=.036, z=.011, droop=.58, slope=.2, look=(.1, 0)),
           nose=dict(z0=.026, zt=-.03, len=.06, w0=.009, w1=.0185, prot=.034),
           mouth=dict(z=-.062, w=.028, smile=-.1, up=.0036, lo=.0046),
           browc=dict(z=.056, x0=.010, x1=.064, slope=-.006, arch=.005, th=.0105, n=10)),
    pose=dict(hipshift=.01, shoulder_tilt=0, lean=(0, .0),
      armR=arm((.19, -.02, .60), (.165, -.165, .655), dict(d=(0, -1, 0), pn=(-1, 0, 0), curl=[(.55, .8, .6)]*4, side=-1, thumb=(.5, .5))),
      armL=arm((-.18, .0, .615), (-.17, -.03, .47), HANG_L), legL=dict(), legR=dict())),
 "beti": dict(h=.95, skin=(.72, .37, .20), kind="kurti", cloth=(.52, .64, .52), hem=.30, sleeve=.8, flare=1.05, pants=(.82, .80, .72), seed=2,
    hair="braid", hairc=[(.012, .010, .014)], brow=(.03, .02, .02), shoe=(.30, .17, .09), yaw=-12, head=dict(tilt=(.04, .06, .09)),
    H=dict(abc=(.076, .082, .099), jaw=.5, square=0, cheek=.002, bags=.002, chin=.0015, mouthpad=.003, brow=.0025,
           eye=dict(r=.031, x=.034, z=.012, droop=.30, slope=-.1, look=(.35, 0)),
           nose=dict(z0=.026, zt=-.022, len=.045, w0=.0075, w1=.0125, prot=.018),
           mouth=dict(z=-.050, w=.022, smile=1.0, up=.0040, lo=.0052),
           browc=dict(z=.056, x0=.011, x1=.058, slope=-.004, arch=.007, th=.0058, n=9)),
    pose=dict(hipshift=-.01, shoulder_tilt=.004, lean=(0, 0),
      armR=arm((.19, -.025, .60), (.08, -.10, .665), dict(d=(-.85, -.2, .3), pn=(0, .75, .3), curl=[(.15, .2, .15)]*4, side=1, thumb=(.7, .4))),
      armL=arm((-.2, -.05, .625), (-.285, -.165, .645), dict(d=(-.45, -.9, .0), pn=(0, 0, 1), curl=[(.25, .3, .25)]*4, side=1, thumb=(.6, .3))), legL=dict(), legR=dict())),
 "doctor": dict(h=1.05, skin=(.55, .26, .11), kind="coat", cloth=(.90, .90, .86), shirt=(.55, .68, .80), hem=.24, sleeve=1.0, flare=1.0, pants=(.09, .10, .13), seed=4,
    hair="short", hairc=[(.04, .03, .03)], brow=(.04, .03, .03), shoe=(.10, .07, .06), yaw=-16, head=dict(tilt=(.05, -.03, -.1)),
    H=dict(abc=(.084, .090, .104), jaw=.12, square=.95, sqtop=.2, cheek=0, chin=.006, brow=.005, bags=.003,
           eye=dict(r=.031, x=.035, z=.012, droop=.40, slope=0, look=(-.1, 0)),
           nose=dict(z0=.026, zt=-.026, len=.055, w0=.0095, w1=.0155, prot=.028),
           mouth=dict(z=-.056, w=.026, smile=.1, up=.0040, lo=.0050),
           browc=dict(z=.058, x0=.012, x1=.062, slope=-.006, arch=.005, th=.0085)),
    pose=dict(hipshift=.0, shoulder_tilt=-.004, lean=(0, 0),
      armL=arm((-.185, -.01, .60), (-.135, -.165, .575), dict(d=(.9, -.1, .35), pn=(0, -.4, .9), curl=[(.5, .5, .4)]*4, side=-1, thumb=(.8, .2))),
      armR=arm((.175, 0, .615), (.17, -.03, .465), HANG_R), legL=dict(), legR=dict())),
}

def build(name, ox=0.0, oy=0.0, yaw=None, turn=None, ex=None):
    import copy
    S = copy.deepcopy(SPECS[name]); P = S["pose"]; H = S["H"]
    ex = ex or {}   # per-shot expression: smile, droop, look=(x,y), tilt=(nod,roll,turn)
    if "smile" in ex: H["mouth"]["smile"] = ex["smile"]
    if "droop" in ex: H["eye"]["droop"] = ex["droop"]
    if "look" in ex: H["eye"]["look"] = tuple(ex["look"])
    if "tilt" in ex: S["head"]["tilt"] = tuple(ex["tilt"])
    root = bpy.data.objects.new(name+"_root", None); geo.link(root)
    skin = M.set_for(name, S["skin"]); skin["brow"] = M.clay(name+"_brow", S["brow"], rough=.6, ridge=180, smudge=20, bump=.4, knife=.9)
    smat = skin["skin"]
    ccol = S["cloth"]
    cm = M.clay(name+"_cloth", ccol, rough=.72, ridge=60, smudge=11, bump=.12, sss=.05, knife=.6)
    # body
    bo, sk = body.build_skin(name+"_body", S, P, smat, root)
    # clothes
    kind = S["kind"]; st = S.get("stoop", 0)
    g = body.garment(name+"_garment", S, P, cm, root)
    if kind in ("kurta", "kurti", "coat"):
        pm = M.clay(name+"_pants", S["pants"], rough=.72, ridge=60, smudge=11, bump=.14, sss=.04, knife=.5)
        body.legs_shell(name+"_legs", S, P, pm, root, cuff=.003, tight=(kind == "kurti"))
    sm = M.clay(name+"_shoe", S["shoe"], rough=.6, ridge=70, smudge=14, bump=.3, knife=.9)
    body.shoes(S, P, sm, M.clay(name+"_strap", tuple(c*.7 for c in S["shoe"]), rough=.55, ridge=80, bump=.2), root)
    # head
    hz = .895; hx = P.get("hipshift", 0)*.2 + P.get("lean", (0, 0))[0]*hz; hy = st*.6 + P.get("lean", (0, 0))[1]*hz
    hroot = bpy.data.objects.new(name+"_head", None); geo.link(hroot, root); hroot.location = (hx, hy, hz)
    ho, tree = sculpt.build_head(H, skin, hroot)
    hair_build(name, S, H, ho, tree, hroot, skin)
    extras(name, S, P, root, cm, skin, hroot, tree)
    # head tilt (x=nod, y=roll, z=turn) in radians
    t = S["head"]["tilt"]; hroot.rotation_euler = (t[0], t[1], (t[2] if (name != "padosan" or "tilt" in ex) else math.radians(-22)) if turn is None else math.radians(turn))
    root.scale = (S["h"],)*3; root.location = (ox, oy, 0); root.rotation_euler = (0, 0, math.radians(S["yaw"] if yaw is None else yaw))
    return root

def hair_build(name, S, H, ho, tree, hroot, skin):
    c = S["hairc"]; kind = S["hair"]
    hm = [M.clay(f"{name}_h{i}", col, rough=.55, ridge=170, smudge=26, bump=.5, knife=1.0) for i, col in enumerate(c)]
    a, b, cc = H["abc"]
    if kind == "coil":
        zf = lambda x, y: .028 + .07*max(0, -y/b) * 1.0 - .02*max(0, y/b) - .0
        hair.cap(ho, hm[0], hroot, lambda x, y: .035 + .045*(-y/b) if y < 0 else .035 - .09*(y/b), thick=.007)
        zfun = lambda x, y: .03 + .05*(-y/b) if y < 0 else .03 - .08*(y/b)
        n = hair.coils(ho, hm, M.plain(name+"_hole", (.01, .008, .008), rough=.5), hroot, zfun, n=210, seed=4, rad=.0085, length=(.020, .032))
    elif kind == "smooth":
        hair.cap(ho, hm[0], hroot, lambda x, y: .028 + .042*(-y/b) if y < 0 else -.02 - .06*(y/b), thick=.008)
        # grey side tufts above ears + receding top texture
    elif kind == "short":
        hair.cap(ho, hm[0], hroot, lambda x, y: .036 + .045*(-y/b) if y < 0 else .0 - .08*(y/b), thick=.008)
        geo.ellipsoid("quiff", (.01, -.05, .084), (.05, .035, .022), hm[0], rot=(.2, 0, .1), parent=hroot, sub=2, seg=24)
    elif kind == "bun":
        hair.cap(ho, hm[0], hroot, lambda x, y: .030 + .04*(-y/b) if y < 0 else -.03 - .07*(y/b), thick=.0075)
        hair.bun((0, b*.98 + .03, -.045), .058, hm[0], hroot)
    elif kind == "braid":
        hair.cap(ho, hm[0], hroot, lambda x, y: .03 + .04*(-y/b) if y < 0 else -.02 - .06*(y/b), thick=.0075)
    S["_hm"] = hm

def extras(name, S, P, root, cm, skin, hroot, tree):
    kind = S["kind"]; hm = S["_hm"]; st = S.get("stoop", 0)
    W = (lambda v: V(v))
    cloth.collar(.785, .054, cm, root, minor=.011, y=st)
    if name == "chacha":
        hair.moustache(tree, hm[0], hroot, zn=-.034, w=.052, th=.0125)
        sw = M.clay("shawl", S["shawl"], rough=.78, ridge=50, smudge=10, bump=.35, sss=.03, knife=.5)
        pts = [cloth.on_body(-95, .48, 1.2, st), cloth.on_body(-110, .66, 1.18, st), cloth.on_body(-75, .775, 1.12, st), V(-.08, .0, .835), V(.0, .075, .81), V(.1, .08, .79),
               V(.17, .01, .8), cloth.on_body(75, .72, 1.28, st) + V(.05, -.02, 0), cloth.on_body(55, .55, 1.3, st), cloth.on_body(35, .38, 1.3, st)]
        cloth.ribbon("shawl", pts, .085, sw, root, pleats=3, amp=.012, thick=.01)
        bt = M.clay("bottle", (.10, .26, .30), rough=.38, ridge=140, bump=.12, sss=.05)
        cloth.bottle((.135, -.21, .60), bt, root)
    elif name == "padosan":
        dr = M.clay("pallu", S["drape"], rough=.7, ridge=70, smudge=10, bump=.3, sss=.05, knife=.5)
        pts = [cloth.on_body(-50, .40, 1.25), cloth.on_body(-40, .50, 1.2), cloth.on_body(-5, .60, 1.2), cloth.on_body(30, .71, 1.22),
               V(.12, -.01, .835), cloth.on_body(115, .75, 1.3), cloth.on_body(150, .60, 1.28), cloth.on_body(165, .42, 1.3), cloth.on_body(170, .28, 1.35)]
        cloth.ribbon("pallu", pts, .095, dr, root, pleats=5, amp=.012, thick=.008, seed=2)
        # nivi pleats at front of skirt
        pleat = M.clay("pleats", S["cloth"], rough=.7, ridge=70, smudge=10, bump=.3, sss=.05)
        cloth.ribbon("nivi", [V(-.0, -.115, .50), V(0, -.15, .30), V(0, -.19, .12)], .12, pleat, root, pleats=7, amp=.014, thick=.008, seed=3)
    elif name == "beti":
        bm = hm[0]
        path = [V(.052, .066, .875), V(.085, .05, .86), V(.108, .0, .835), V(.112, -.05, .79), V(.105, -.098, .72), V(.095, -.108, .62), V(.09, -.106, .52), V(.09, -.095, .42)]
        hair.braid(path, bm, root, n=26, r0=.0155)
    elif name == "doctor":
        # lapels + shirt V
        sh = M.clay("shirt", S["shirt"], rough=.7, ridge=60, bump=.2, sss=.05)
        cloth.box("shirtv", (0, -.082, .70), (.034, .006, .062), (.0, 0, 0), sh, root, bevel=.004)
        for sx in (-1, 1):
            cloth.box("lapel", (sx*.045, -.087, .685), (.026, .0055, .075), (0, sx*-.1, sx*.35), cm, root)
            geo.ellipsoid("button", (sx*.012, -.088, .60 - (0 if sx < 0 else .06)), (.007, .004, .007), M.plain("btn", (.7, .7, .7), rough=.4), parent=root, sub=1, seg=12)
        # stethoscope
        dk = M.clay("steth", (.12, .12, .13), rough=.45, ridge=100, bump=.1)
        bg = geo.Bag(); pth = []
        for i in range(24):
            t = math.pi*(.1 + 1.8*i/23) ; pth.append(V(math.sin(t)*.05, -math.cos(t)*.052 + .0, .79 - .04*(1-abs(math.cos(t)))*0))
        bg.tube(pth, [.0042]*24, 8); bg.obj("steth_neck", dk, root, 1)
        bg2 = geo.Bag(); bg2.tube([V(-.045, -.045, .78), V(-.05, -.082, .72), V(-.04, -.098, .63), V(-.03, -.100, .55)], [.0042]*4, 8); bg2.obj("steth_tube", dk, root, 1)
        geo.ellipsoid("steth_piece", (-.03, -.102, .535), (.019, .008, .019), M.clay("steth_m", (.6, .6, .62), rough=.3, ridge=100, bump=.05), parent=root, sub=2, seg=20)
        # clipboard
        cloth.box("clipboard", (-.095, -.185, .625), (.07, .007, .095), (.15, .0, .25), M.clay("board", (.55, .38, .2), rough=.5, ridge=100, bump=.2), root)
        cloth.box("paper", (-.095, -.194, .628), (.06, .002, .082), (.15, .0, .25), M.clay("paper", (.92, .9, .84), rough=.8, ridge=40, bump=.05), root, bevel=.001)
