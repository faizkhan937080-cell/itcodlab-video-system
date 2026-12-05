"""Motion-graphics QA for the glass-bar ranking scene (template 'rankbars', RankBars.tsx). No rendering.
Reads remotion/src/components/rankbars/rankbars.json - the SAME file the TSX builds from.
Per bar beat (25/55/85 % of the beat) it BLOCKs: bar not standing on the floor / height not equal to its percentage (honest chart),
bar clipped by the frame margin, focus bar too small in frame (width < 55 % or height < 50 %), caption overlapping the bar > 6 % of height,
bar without its own motion (range < 0.08) or growth that does not settle inside the beat, camera not moving. The overview beat needs all bars in frame."""
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "remotion" / "src" / "components" / "rankbars" / "rankbars.json"
TSX = ROOT / "remotion" / "src" / "components" / "RankBars.tsx"
W, H = 1080, 1920
CAP_BAND = (0.61 * H, 0.75 * H)   # captions: centre at 68 % of the height, two lines


def load(path=SPEC):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def smooth(x):
    k = min(1, max(0, x))
    return k * k * (3 - 2 * k)


def back(x):
    k = min(1, max(0, x))
    return 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2


def cam_at(spec, ev, t):
    keys = sorted(({"t": ev.get(k["ev"], 0) + k["dt"], "pos": k["pos"], "look": k["look"]} for k in spec["camera"]["keys"]), key=lambda k: k["t"])
    i = 0
    while i < len(keys) - 1 and t >= keys[i + 1]["t"]:
        i += 1
    a, b = keys[i], keys[min(i + 1, len(keys) - 1)]
    k = 0 if a is b else smooth((t - a["t"]) / max(0.001, b["t"] - a["t"]))
    pos = [p + (q - p) * k for p, q in zip(a["pos"], b["pos"])]
    pos[0] += math.sin(t * 0.5) * 0.12
    pos[1] += math.sin(t * 0.37) * 0.06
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
    return np.stack([((v @ r) / (zc * th * (W / H)) * 0.5 + 0.5) * W, (0.5 - (v @ u) / (zc * th) * 0.5) * H], 1)


def bar_h(b, t, ev):
    t0 = ev.get(b["ev"], 1e9)
    return 0.0 if t < t0 else b["h"] * min(1.04, back((t - t0) / b["grow"]))


def corners(b, h, w):
    return np.array([[b["x"] + sx * w / 2, y, sz * w / 2] for sx in (-1, 1) for sz in (-1, 1) for y in (0, h)])


def beats(spec, ev, end):
    bs = spec["bars"]
    out = []
    for i, b in enumerate(bs):
        t0 = ev[b["ev"]]
        t1 = ev[bs[i + 1]["ev"]] if i + 1 < len(bs) else ev["wrap"]
        out.append((b, t0, t1))
    return out


def check_plan(plan, spec=None, limits=None):
    sc = next(s for s in plan["scenes"] if s.get("template") == "rankbars")
    spec = spec or load()
    L = {**spec["limits"], **(limits or {})}
    ev, end = sc["props"]["ev"], sc["props"].get("end_s", sc["duration_s"])
    res = []
    tsx = TSX.read_text(encoding="utf-8") if TSX.exists() else ""
    for b, t0, t1 in beats(spec, ev, end):
        label = f"{b['name']}@{t0:.1f}s"
        bad = []
        if "rankbars.json" not in tsx:
            bad.append(("BLOCK", "RankBars.tsx does not read rankbars.json (spec != code)"))
        if abs(b["h"] - b["pct"] * spec["unit_per_pct"]) > 0.01:
            bad.append(("BLOCK", f"bar height {b['h']} is not {b['pct']} % x {spec['unit_per_pct']} (chart would lie)"))
        if abs(spec["floor_y"]) > L["pen_tol"]:
            bad.append(("BLOCK", "bar base is not on the floor"))
        if b["h"] < L["min_range"]:
            bad.append(("BLOCK", f"bar has no motion range ({b['h']} < {L['min_range']})"))
        if t0 + b["grow"] > t1 + 0.05:
            bad.append(("BLOCK", f"growth ({b['grow']} s) does not settle inside the beat ({t1 - t0:.1f} s)"))
        for f in (0.25, 0.55, 0.85):
            t = t0 + (t1 - t0) * f
            pos, look = cam_at(spec, ev, t)
            pts = project(corners(b, bar_h(b, t, ev), spec["bar_w"]), pos, look, spec["fov"])
            x0, y0 = pts.min(0)
            x1, y1 = pts.max(0)
            m = L["safe_margin"]
            tag = f"{f:.0%}"
            top_ok = b.get("tower") and L.get("tower_top_exempt")   # a bar still growing may leave through the top edge (camera follows it up)
            if x0 < m * W or x1 > W * (1 - m) or (y0 < m * H and not top_ok) or y1 > H * (1 - m):
                bad.append(("BLOCK", f"bar clipped by the frame margin at {tag} ({x0:.0f}-{x1:.0f} x, {y0:.0f}-{y1:.0f} y)"))
            if f >= 0.55 and (x1 - x0) / W < L["min_focus_width"] and (y1 - y0) / H < L["min_focus_height"]:
                bad.append(("BLOCK", f"focus bar too small at {tag}: {(x1 - x0) / W:.0%} wide, {(y1 - y0) / H:.0%} tall"))
            ov = min(y1, CAP_BAND[1]) - max(y0, CAP_BAND[0])
            if ov > 0.06 * H:
                bad.append(("BLOCK", f"caption band overlaps the bar by {ov:.0f}px at {tag}"))
        v = "BLOCK" if any(i[0] == "BLOCK" for i in bad) else "WARN" if bad else "PASS"
        res.append((label, v, sorted({m for _, m in bad})))
    # overview beat: every bar inside the frame
    t = ev["wrap"] + 1.2
    pos, look = cam_at(spec, ev, t)
    bad = []
    for b in spec["bars"]:
        pts = project(corners(b, b["h"], spec["bar_w"]), pos, look, spec["fov"])
        x0, y0 = pts.min(0)
        x1, y1 = pts.max(0)
        if x0 < L["safe_margin"] * W or x1 > W * (1 - L["safe_margin"]) or y0 < L["safe_margin"] * H:
            bad.append(("BLOCK", f"{b['name']} outside the frame in the overview"))
    p0, _ = cam_at(spec, ev, ev["n3"] + 0.2)
    p1, _ = cam_at(spec, ev, ev["wrap"] + 0.5)
    if np.linalg.norm(p0 - p1) < 0.5:
        bad.append(("BLOCK", "camera does not move"))
    res.append(("overview", "BLOCK" if bad else "PASS", sorted({m for _, m in bad})))
    return res


def beat_times(plan, per=3):
    sc = next((s for s in plan.get("scenes", []) if s.get("template") == "rankbars"), None)
    if not sc:
        return []
    ev = sc["props"]["ev"]
    fr = [0.25, 0.55, 0.85][:per]
    out = [round(t0 + (t1 - t0) * f, 2) for _, t0, t1 in beats(load(), ev, 0) for f in fr]
    return out + [round(ev["wrap"] + 1.2, 2)]
