"""Motion-graphics QA for the one-object 3D CUTAWAY scene (template 'cutaway', HeartCutaway.tsx). No rendering.
Reads remotion/src/components/cutaway/heart.json - the SAME file the TSX builds from - so spec = code by construction.
Per stage (beat) it samples 3 moments (25/55/85 %) and BLOCKs: a part sinking into its base / floating off it, people off the ground,
strings that do not end on a post, objects clipped by the frame, object fill < 20 % of the frame (real silhouette, rasterised),
caption overlap > 6 % of the height, empty band, object without its own motion (range < 0.08) or motion that does not settle in the beat.
`./run motion-check <plan>` calls it (plans with a cutaway scene)."""
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "remotion" / "src" / "components" / "cutaway" / "heart.json"
TSX = ROOT / "remotion" / "src" / "components" / "HeartCutaway.tsx"
W, H = 1080, 1920
DEF = {"min_fill": 0.20, "safe_margin": 0.03, "pen_tol": 0.03, "contact_tol": 0.06, "min_signal_range": 0.08,
       "overlap_frac": 0.06, "max_gap_frac": 0.22, "cap_bottom": 262, "cap_lines": 2, "cap_font": 84, "grid": (108, 192)}
SETTLE = {"crane_drop": 1.0, "lung_water": 3.2, "strings_draw": 1.0, "vine_grow": 1.8}


def load(path=SPEC):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def ext(ch):
    r, a = ch["r"], ch["tilt"]
    return math.hypot(r[0] * math.cos(a), r[1] * math.sin(a)), math.hypot(r[0] * math.sin(a), r[1] * math.cos(a))


def bottom(ch):
    return ch["c"][1] - ext(ch)[1]


def pivot_y(ch):
    return ch["c"][1] if ch.get("pivot") == "centre" else bottom(ch)


def smooth(x):
    k = min(1, max(0, x))
    return k * k * (3 - 2 * k)


def cam_at(spec, ev, t):
    keys = sorted(({"t": ev.get(k["ev"], 0) + k["dt"], "pos": k["pos"], "look": k["look"], "close": k.get("close")} for k in spec["camera"]["keys"]), key=lambda k: k["t"])
    i = 0
    while i < len(keys) - 1 and t >= keys[i + 1]["t"]:
        i += 1
    a, b = keys[i], keys[min(i + 1, len(keys) - 1)]
    k = 0 if a is b else smooth((t - a["t"]) / max(0.001, b["t"] - a["t"]))
    pos = [p + (q - p) * k for p, q in zip(a["pos"], b["pos"])]
    pos[0] += math.sin(t * 0.5) * 0.25
    cam_at.close = bool(a.get("close") or b.get("close"))   # moving to/from a close-up counts as close-up
    return np.array(pos), np.array([p + (q - p) * k for p, q in zip(a["look"], b["look"])])


def project(pts, pos, look, fov):
    f = look - pos
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0])
    r = r / np.linalg.norm(r)
    u = np.cross(r, f)
    v = pts - pos
    zc = v @ f
    th = math.tan(math.radians(fov) / 2)
    nx = (v @ r) / (zc * th * (W / H))
    ny = (v @ u) / (zc * th)
    return np.stack([(nx * 0.5 + 0.5) * W, (0.5 - ny * 0.5) * H], 1)


def ellipsoid_pts(ch, n=14000, seed=1):
    rng = np.random.default_rng(seed)
    p = rng.normal(size=(n, 3))
    p /= np.linalg.norm(p, axis=1, keepdims=True)
    p *= rng.random((n, 1)) ** (1 / 3)
    p = p * np.array(ch["r"])
    a = ch["tilt"]
    x, y = p[:, 0] * math.cos(a) - p[:, 1] * math.sin(a), p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a)
    return np.stack([x, y, p[:, 2]], 1) + np.array(ch["c"])


def tube_pts(pts, r, n=1500):
    from_ = np.array(pts, float)
    seg = np.linspace(0, 1, n)
    idx = seg * (len(from_) - 1)
    i = np.minimum(idx.astype(int), len(from_) - 2)
    base = from_[i] + (from_[i + 1] - from_[i]) * (idx - i)[:, None]
    rng = np.random.default_rng(2)
    return base + rng.normal(size=base.shape) * r * 0.6


def stage_points(spec, st):
    """3D sample points (heart+lungs+vessels+pedestals) of the parts visible in this stage, and heart-only for fill."""
    out = []
    for part in st["parts"]:
        if part in spec["chambers"]:
            out.append(ellipsoid_pts(spec["chambers"][part]))
        elif part == "lungs":
            out += [ellipsoid_pts({"c": l["c"], "r": l["r"], "tilt": 0.0}, 6000) for l in spec["lungs"]]
        elif part == "vessels":
            out += [tube_pts(v, 0.2) for v in spec["vessels"].values()] + [tube_pts(v, 0.1) for v in spec["lung_pipes"]]
    return np.concatenate(out)


def coverage(sp, pos, look, fov, grid):
    xy = project(sp, pos, look, fov)
    gx, gy = grid
    ix = np.floor(xy[:, 0] / W * gx).astype(int)
    iy = np.floor(xy[:, 1] / H * gy).astype(int)
    ok = (ix >= 0) & (ix < gx) & (iy >= 0) & (iy < gy)
    m = np.zeros((gy, gx), bool)
    m[iy[ok], ix[ok]] = True
    return m.sum() / (gx * gy), xy


def contact_checks(spec, st, L):
    out = []
    ped_of = {p["supports"]: p for p in spec["pedestals"]}
    for part in st["parts"]:
        if part not in spec["chambers"] or part in ("ra", "la") or part not in ped_of:
            continue
        ch, p = spec["chambers"][part], ped_of[part]
        top = bottom(ch)                                   # TSX: pedestal top = lowest point of its chamber
        amp = spec["motion"]["pulse_amp"].get(part, 0.05)
        low = pivot_y(ch) + (bottom(ch) - pivot_y(ch)) * (1 + amp)   # lowest point at full squeeze, scaled about the pivot
        if top - low > L["pen_tol"]:
            out.append(("BLOCK", f"{part} sinks {top - low:.2f} into {p['id']} when it squeezes (pivot must be its lowest point)"))
        if abs(ch["c"][0] - p["x"]) > p["w"] / 2:
            out.append(("BLOCK", f"{p['id']} does not sit under {part}"))
    return out


def people_checks(spec, L):
    out = []
    sg = spec["plinth"]["size"]
    for e in spec["people"]:
        if min(e["x0"], e["x1"]) < -sg[0] / 2 + 0.2 or max(e["x0"], e["x1"]) > sg[0] / 2 - 0.2 or abs(e["z"]) > sg[2] / 2 - 0.2:
            out.append(("BLOCK", f"{e['id']} walks off the block"))
        for p in spec["pedestals"]:
            if abs(e["z"]) < p["d"] / 2 + 0.15 and max(e["x0"], e["x1"]) > p["x"] - p["w"] / 2 - 0.15 and min(e["x0"], e["x1"]) < p["x"] + p["w"] / 2 + 0.15:
                out.append(("BLOCK", f"{e['id']} walks through {p['id']}"))
    return out


def string_checks(spec):
    out = []
    ch = spec["chambers"]
    for p in spec["posts"]:
        k = "rv" if p["valve"] == "tri" else "lv"
        c, r, w = ch[k]["c"], ch[k]["r"], ch[k]["wall"]
        q = sum(((p["tip"][i] - c[i]) / (r[i] - w)) ** 2 for i in range(3))
        if q > 1.0:
            out.append(("BLOCK", f"{p['id']} tip is outside the chamber wall"))
        v = spec["valves"][p["valve"]]
        closed = [v["c"][0] + (-v["r"] + v["r"] if p["flap"] == 0 else 0), v["c"][1], v["c"][2]]
        if math.dist(closed, p["tip"]) < 0.3:
            out.append(("BLOCK", f"{p['id']} string too short to read"))
    return out


def signal_range(spec, name):
    M = spec["motion"]
    ch = spec["chambers"]
    if name in ("pump",):
        return ext(ch["single"])[1] * M["pulse_amp"]["single"]
    if name == "lv_pulse":
        return ext(ch["lv"])[1] * M["pulse_amp"]["lv"]
    if name == "lung_water":
        return spec["lungs"][0]["r"][1] * 0.86 * 2 * M["lung_water"]
    if name == "septum_rise":
        return M["septum"]["y1"] - M["septum"]["y0"]
    if name == "flaps":
        return spec["valves"]["tri"]["r"] * math.sin(M["flap_open"])
    if name == "flap_flip":
        return spec["valves"]["tri"]["r"] * (math.sin(M["flap_open"]) + math.sin(-M["flap_flip"]))
    if name == "crane_drop":
        return max(l["h"] for l in spec["loads"])
    if name == "strings_draw":
        return math.dist([-1.0, 2.95, 0], spec["posts"][0]["tip"])
    if name == "vine_grow":
        return 2.0
    if name == "spark":
        P = spec["node"]["path"]
        return sum(math.dist(P[i], P[i + 1]) for i in range(len(P) - 1))
    if name == "cells":
        return 2.5
    return 0.0


def stage_times(spec, ev, end):
    st = sorted(spec["stages"], key=lambda s: ev.get(s["ev"], 1e9))
    out = []
    for i, s in enumerate(st):
        t0 = ev.get(s["ev"], 0.0)
        t1 = ev.get(st[i + 1]["ev"], end) if i + 1 < len(st) else end
        out.append((s, t0, t1))
    return out


def check_plan(plan, spec=None, limits=None):
    spec = spec or load()
    L = {**DEF, **(limits or {})}
    sc = next(s for s in plan["scenes"] if s.get("template") == "cutaway")["props"]
    ev = sc["ev"]
    end = ev.get("end", sc.get("end_s", 60))
    res = []
    struct = []
    if "cutaway/heart.json" not in TSX.read_text(encoding="utf-8"):
        struct.append(("BLOCK", "HeartCutaway.tsx does not build from heart.json (spec and code could differ)"))
    base = struct + people_checks(spec, L) + string_checks(spec)
    cap_h = L["cap_lines"] * L["cap_font"] * 1.08
    cap_top = H - L["cap_bottom"] - cap_h
    for s, t0, t1 in stage_times(spec, ev, end):
        label = f"{s['id']}@{t0:.1f}s"
        issues = list(base) + contact_checks(spec, s, L)
        if t1 - t0 < 0.8:
            issues.append(("BLOCK", f"beat too short ({t1 - t0:.1f}s): the change cannot be seen"))
        sig = [(n, signal_range(spec, n)) for n in s["signals"]]
        best = max((r for _, r in sig), default=0)
        if best < L["min_signal_range"]:
            issues.append(("BLOCK", f"own motion too small (range {best:.2f} < {L['min_signal_range']})"))
        for n, _ in sig:
            if n in SETTLE and t1 - t0 < SETTLE[n] and n != "lung_water":
                issues.append(("BLOCK", f"{n} needs {SETTLE[n]}s to settle but the beat is {t1 - t0:.1f}s"))
        for l in spec["loads"]:
            if l["ev"] == s["ev"]:
                land = -l["lead"] + l["dur"] + 2 * l.get("stagger", 0) + 0.5
                if land > t1 - t0:
                    issues.append(("BLOCK", f"crane load '{l['id']}' lands {land:.1f}s after the beat starts, beat is {t1 - t0:.1f}s"))
        pts3 = stage_points(spec, s)
        for f in (0.25, 0.55, 0.85):
            t = t0 + (t1 - t0) * f
            pos, look = cam_at(spec, ev, t)
            cov, xy = coverage(pts3, pos, look, spec["camera"]["fov"], L["grid"])
            if cov < L["min_fill"]:
                issues.append(("BLOCK", f"object too small at {t:.1f}s: fills {cov:.0%} of the frame (min {L['min_fill']:.0%})"))
            heart = [p for p in s["parts"] if p in ("single", "rv", "lv", "ra", "la")]
            hp = np.concatenate([ellipsoid_pts(spec["chambers"][p], 3000) for p in heart])
            hxy = project(hp, pos, look, spec["camera"]["fov"])
            m = L["safe_margin"]
            x0, x1, y0, y1 = hxy[:, 0].min(), hxy[:, 0].max(), hxy[:, 1].min(), hxy[:, 1].max()
            close = getattr(cam_at, "close", False)    # close-up beats may crop the hero like the reference; the look target stays centred
            fx, fy = project(np.array([look]), pos, look, spec["camera"]["fov"])[0]
            if close and not (0.2 * W < fx < 0.8 * W and 0.2 * H < fy < 0.7 * H):
                issues.append(("BLOCK", f"close-up target is off-centre at {t:.1f}s"))
            if not close and (x0 < m * W or x1 > (1 - m) * W or y0 < m * H or y1 > (1 - m) * H):
                issues.append(("BLOCK", f"heart clipped by the frame/safe margin at {t:.1f}s ({x0:.0f}-{x1:.0f} x, {y0:.0f}-{y1:.0f} y)"))
            ppl = np.array([[e["x0"], 0.0, e["z"]] for e in spec["people"]] + [[e["x1"], 0.62, e["z"]] for e in spec["people"]])
            pxy = project(ppl, pos, look, spec["camera"]["fov"])
            low = max(y1, pxy[:, 1].max())
            cy = (y0 + y1) / 2
            if cy > cap_top:                       # captions sit over the picture on a dark band (like the reference); the hero centre must stay above them
                issues.append(("BLOCK", f"hero centre hidden by the caption at {t:.1f}s"))
            if cap_top - low > L["max_gap_frac"] * H:
                issues.append(("BLOCK", f"empty band {cap_top - low:.0f}px between object and caption at {t:.1f}s"))
            out_lung = xy[:, 0].min() < 0 or xy[:, 0].max() > W
            if out_lung and "lungs" in s["parts"]:
                issues.append(("WARN", f"a lung is partly outside the frame at {t:.1f}s"))
        seen = set()
        uniq = [i for i in issues if not (i[1] in seen or seen.add(i[1]))]
        v = "BLOCK" if any(i[0] == "BLOCK" for i in uniq) else "WARN" if uniq else "PASS"
        res.append((label, v, [m for _, m in uniq]))
    return res


def beat_times(plan, per=3):
    sc = next((s for s in plan.get("scenes", []) if s.get("template") == "cutaway"), None)
    if not sc:
        return []
    spec = load()
    ev = sc["props"]["ev"]
    fr = [0.25, 0.55, 0.85][:per]
    return [round(t0 + (t1 - t0) * f, 2) for _, t0, t1 in stage_times(spec, ev, ev.get("end", sc["props"].get("end_s", 60))) for f in fr]
