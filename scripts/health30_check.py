"""Motion-graphics QA for the Integrity health-test explainer (template 'health30', Health30.tsx; fork of tiles_check.py). No rendering.
Reads remotion/src/components/saas30/saas30.json - the SAME file the TSX builds from.
Per beat it BLOCKs: tiles outside the frame/safe margin or overlapping each other (orbit, matrix, shelf, final grid), app names wider than the tile pitch,
card text wider than its card, card not fitting between the badge row and the progress bar / captions, events out of order or outside their row window,
logo file missing, tile without its own motion (activation pop), final grid colliding with the comment pill."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "remotion" / "src" / "components" / "health30" / "health30.json"
TSX = ROOT / "remotion" / "src" / "components" / "Health30.tsx"
ICONS = ROOT / "remotion" / "src" / "components" / "health30" / "icons.json"
LOGO = ROOT / "remotion" / "public" / "brand" / "integrity-logo-v2-clear.png"
W, H = 1080, 1920
MARGIN = 0.03
FONT = str(ROOT / "config" / "fonts" / "Inter-Bold.otf")   # real Inter Bold (weights 600-800 are within about 3 % of it)
INTER_K = 1.03


def use(plan):
    """habit30 (fork of Health30) reads its own json/tsx/icons; same checks."""
    global SPEC, TSX, ICONS, NAME
    n = "habit30" if any(sc.get("template") == "habit30" for sc in plan.get("scenes", [])) else "health30"
    NAME = n
    SPEC = ROOT / "remotion" / "src" / "components" / n / f"{n}.json"
    TSX = ROOT / "remotion" / "src" / "components" / n.capitalize() / ".." / f"{n.capitalize()}.tsx"
    TSX = ROOT / "remotion" / "src" / "components" / f"{n.capitalize()}.tsx"
    ICONS = ROOT / "remotion" / "src" / "components" / n / "icons.json"


NAME = "health30"


def load(path=None):
    return json.loads(Path(path or SPEC).read_text(encoding="utf-8"))


def text_w(s, px):
    try:
        from PIL import ImageFont
        return ImageFont.truetype(FONT, 100).getlength(s) * px / 100 * INTER_K
    except Exception:  # noqa: BLE001
        return len(s) * px * 0.57


def out_t(spec, r):
    rows = spec["rows"]
    return rows[r + 1]["in"] - 0.1 if r < len(rows) - 1 else spec["ev"]["finale"]


def beats(spec):
    ev = spec["ev"]
    b = [("hook", 0.0, ev["snap"]), ("matrix", ev["snap"], ev["collapse"])]
    for r, row in enumerate(spec["rows"]):
        b.append((row["id"], row["in"] if r else ev["collapse"], out_t(spec, r)))
    b.append(("finale", ev["finale"], ev["end"]))
    return b


def overlap(a, b, gap=6):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def boxes(cells):
    return [(x - s / 2, y - s / 2, x + s / 2, y + s / 2) for x, y, s in cells]


def grid(g):
    p = g["cell"] + g["gap"]
    return [(g["cx"] + (c - 2) * p, g["cy"] + (r - 2.5) * p, g["cell"]) for r in range(6) for c in range(5)]


def inside(bx, m=MARGIN):
    return bx[0] >= m * W and bx[2] <= W * (1 - m) and bx[1] >= m * H and bx[3] <= H * (1 - m)


def static_issues(spec):
    L, bad = spec["layout"], []
    # matrix + final grid
    for name in ("matrix", "final"):
        cells = grid(spec[name])
        bx = boxes(cells)
        if not all(inside(b) for b in bx):
            bad.append((name, "tile outside the safe frame"))
        for i in range(len(bx)):
            for j in range(i + 1, len(bx)):
                if overlap(bx[i], bx[j], 8):
                    bad.append((name, f"tiles {i} and {j} overlap"))
        top, bot = min(b[1] for b in bx), max(b[3] for b in bx)
        if top < L["header_y"] + 50:
            bad.append((name, f"grid top {top:.0f} touches the header"))
        if name == "final" and bot > L["pill_top"] - 14:
            bad.append((name, f"grid bottom {bot:.0f} collides with the comment pill (top {L['pill_top']})"))
    if not LOGO.exists():
        bad.append(("hook", "logo file missing: brand/integrity-logo-v2-clear.png"))
    # shelf
    h = spec["hero"]
    sh = [(540 + (c - 2) * (h["tile"] + h["gap"]), h["y"], h["tile"]) for c in range(5)]
    if not all(inside(b) for b in boxes(sh)):
        bad.append(("shelf", "hero tile outside the safe frame"))
    pitch = h["tile"] + h["gap"]
    for row in spec["rows"]:
        for a in row["apps"]:
            if a["id"] not in json.loads(ICONS.read_text(encoding="utf-8")):
                bad.append((row["id"], f"icon missing: {a['id']}"))
            w = text_w(a["name"], 22)
            if w > pitch - 6:
                bad.append((row["id"], f"name '{a['name']}' is {w:.0f}px wide, tile pitch {pitch}"))
    # vertical budget: badge < shelf < names < card < progress < captions < footer
    shelf_bottom = h["y"] + L["names_dy"] + 10
    card_bot = L["card_top"] + L["card_h"]
    cap_top = L["caption_y"] * H - 0.5 * 2 * 88 * 1.18
    if not (L["badge_y"] + 34 < h["y"] - h["tile"] / 2):
        bad.append(("layout", "badge overlaps the shelf"))
    if shelf_bottom > L["card_top"]:
        bad.append(("layout", f"names bottom {shelf_bottom:.0f} below card top {L['card_top']}"))
    cap_bot = L["caption_y"] * H + 0.5 * 2 * 88 * 1.18
    if card_bot > cap_top - 10:
        bad.append(("layout", f"card bottom {card_bot} collides with two-line captions (top {cap_top:.0f})"))
    if L["progress_y"] - 40 < cap_bot:
        bad.append(("layout", f"progress counter (top {L['progress_y'] - 40}) collides with captions (bottom {cap_bot:.0f})"))
    if L["progress_y"] + 24 > L["footer_y"] - 38 - 10:
        bad.append(("layout", "progress bar collides with the footer"))
    # orbit
    o = spec["orbit"]
    if o["cx"] - o["rx"] - o["tile"] * 0.75 < MARGIN * W or o["cx"] + o["rx"] + o["tile"] * 0.75 > W * (1 - MARGIN):
        bad.append(("hook", "orbit tiles leave the frame sideways"))
    if o["cy"] - o["ry"] - o["tile"] * 0.75 < L["header_y"] + 20 or o["cy"] + o["ry"] + o["tile"] * 0.75 > L["footer_y"] - 50:
        bad.append(("hook", "orbit tiles hit the header or footer"))
    # card text fit (inner width 900 - 96)
    inner = 900 - 96
    for lab, s, px, avail in [("lab status A", "Low Energy — Ferritin: 8 ng/mL · Vit D: 14", 33, 2 * (inner - 68 - 26 - 24)),
                              ("lab status B", "Root Cause Found — Actionable fix · 0 guesswork", 33, 2 * (inner - 68 - 26 - 24)),
                              ("lab header", "energy-panel · lab report", 30, inner - 14 - 14 - 118 - 20),
                              ("heart title", "Preventive Heart Summary", 37, inner - 70 - 18 - 130),
                              ("heart text", "Early cholesterol & sugar trends checked. Preventive plan is ready before...", 35, 2 * inner),
                              ("heart foot", "guided by Integrity Hospital", 24, inner - 92 - 14 - 40),
                              ("gut 1", "Morning acidity", 35, inner - 40 - 160), ("gut 2", "Post-meal bloating", 35, inner - 40 - 160), ("gut 3", "Fatty liver scan", 35, inner - 40 - 180),
                              ("bio title", "What's actually behind it", 40, inner),
                              ("bio row", "Morning Cortisol", 33, inner - 112 - 16 - 150),
                              ("bio footer", "Hidden triggers found | 3 / 3", 37, inner),
                              ("annual title", "Annual Checkup · Summary", 37, inner - 56),
                              ("annual b3", "Next routine check in 12 months", 35, inner - 38 - 22),
                              ("doctor pill", "Doctor reviewed ✓", 33, 420),
                              ("guide header", "Evening Recovery Routine", 34, 2 * (430 - 56)),
                              ("plan title", "Deep Sleep Reset", 56, 2 * (430 - 68)),
                              ("footer 1", "@integrityhospital", 23, 960 / 3 - 30 - 10 - 30), ("footer 2", "Integrity Hospital", 23, 960 / 3 - 30 - 10 - 30), ("footer 3", "/integrityhospital", 23, 960 / 3 - 30 - 10 - 30)]:
        w = text_w(s, px)
        if w > avail:
            bad.append(("cards", f"{lab}: text {w:.0f}px wider than {avail:.0f}px"))
    return bad


def check_plan(plan, spec=None):
    use(plan)
    spec = spec or load()
    ev = spec["ev"]
    tsx = TSX.read_text(encoding="utf-8") if TSX.exists() else ""
    st = static_issues(spec)
    res = []
    for name, t0, t1 in beats(spec):
        bad = []
        if f"{NAME}.json" not in tsx:
            bad.append(("BLOCK", f"{NAME}.tsx does not read {NAME}.json (spec != code)"))
        bad += [("BLOCK", m) for n, m in st if n == name or n in ("layout", "cards") and name not in ("hook", "matrix", "finale")]
        row = next((r for r in spec["rows"] if r["id"] == name), None)
        if row:
            acts = row["acts"]
            if acts != sorted(acts) or len(acts) != 5 or len(row["apps"]) != 5:
                bad.append(("BLOCK", "row needs 5 apps and 5 sorted activation times"))
            if acts[0] < t0 or acts[-1] > t1 - 0.5:
                bad.append(("BLOCK", f"activations {acts[0]}-{acts[-1]} outside the row window {t0:.1f}-{t1:.1f}"))
            if min(b - a for a, b in zip(acts, acts[1:])) < 0.5:
                bad.append(("BLOCK", "activations closer than 0.5 s: pop + sparkles would overlap"))
        if name == "finale":
            order = [ev["finale"], ev["flash"], ev["sweep"], ev["pill"], ev["type"][0], ev["post"], ev["end"]]
            if order != sorted(order):
                bad.append(("BLOCK", "finale events out of order"))
        res.append((f"{name}@{t0:.1f}s", "BLOCK" if any(v == "BLOCK" for v, _ in bad) else "PASS", [m for _, m in bad]))
    # card events inside their rows
    byrow = {"fatigue": ("report", "fixed"), "heart": ("heart", "clear"), "gut": ("gut", "flag"), "hormones": ("bio", "total"), "sleep": ("consult", "fan"), "annual": ("annual", "doctor")}
    for i, (name, t0, t1) in enumerate(beats(spec)):
        if name in byrow:
            for k in byrow[name]:
                if not (t0 <= ev[k] <= t1 - 0.2):
                    lab, v, r = res[i]
                    res[i] = (lab, "BLOCK", r + [f"event {k}@{ev[k]} outside the row window"])
    return res


def beat_times(plan, per=3):
    use(plan)
    spec = load()
    out = []
    for _, t0, t1 in beats(spec):
        out += [round(t0 + (t1 - t0) * f, 2) for f in (0.25, 0.55, 0.85)[:per]]
    return out
