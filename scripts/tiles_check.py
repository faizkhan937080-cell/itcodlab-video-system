"""Motion-graphics QA for the SaaS tile explainer (template 'saas30', Saas30.tsx). No rendering.
Reads remotion/src/components/saas30/saas30.json - the SAME file the TSX builds from.
Per beat it BLOCKs: tiles outside the frame/safe margin or overlapping each other (orbit, matrix, shelf, final grid), app names wider than the tile pitch,
card text wider than its card, card not fitting between the badge row and the progress bar / captions, events out of order or outside their row window,
logo file missing, tile without its own motion (activation pop), final grid colliding with the comment pill."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "remotion" / "src" / "components" / "saas30" / "saas30.json"
TSX = ROOT / "remotion" / "src" / "components" / "Saas30.tsx"
LOGOS = ROOT / "remotion" / "public" / "assets" / "logos"
W, H = 1080, 1920
MARGIN = 0.03
FONT = str(ROOT / "config" / "fonts" / "Inter-Bold.otf")   # real Inter Bold (weights 600-800 are within about 3 % of it)
INTER_K = 1.03


def load(path=SPEC):
    return json.loads(Path(path).read_text(encoding="utf-8"))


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
        if name == "final" and bot > 1262 - 14:
            bad.append((name, f"grid bottom {bot:.0f} collides with the comment pill (top 1262)"))
    # shelf
    h = spec["hero"]
    sh = [(540 + (c - 2) * (h["tile"] + h["gap"]), h["y"], h["tile"]) for c in range(5)]
    if not all(inside(b) for b in boxes(sh)):
        bad.append(("shelf", "hero tile outside the safe frame"))
    pitch = h["tile"] + h["gap"]
    for row in spec["rows"]:
        for a in row["apps"]:
            if not (LOGOS / a["file"]).exists():
                bad.append((row["id"], f"logo file missing: {a['file']}"))
            w = text_w(a["name"], 21)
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
    if card_bot > L["progress_y"] - 40:
        bad.append(("layout", f"card bottom {card_bot} collides with the progress bar"))
    if L["progress_y"] + 20 > cap_top:
        bad.append(("layout", f"progress bar collides with captions (top {cap_top:.0f})"))
    # orbit
    o = spec["orbit"]
    if o["cx"] - o["rx"] - o["tile"] * 0.75 < MARGIN * W or o["cx"] + o["rx"] + o["tile"] * 0.75 > W * (1 - MARGIN):
        bad.append(("hook", "orbit tiles leave the frame sideways"))
    if o["cy"] - o["ry"] - o["tile"] * 0.75 < L["header_y"] + 20 or o["cy"] + o["ry"] + o["tile"] * 0.75 > L["footer_y"] - 50:
        bad.append(("hook", "orbit tiles hit the header or footer"))
    # card text fit (inner width 900 - 96)
    inner = 900 - 96
    for lab, s, px, avail in [("deploy fail", "Build failed — TypeError: cannot read 'user'", 27, inner - 60 - 24 - 54 - 20),
                              ("deploy live", "Live — my-app.vercel.app · 0 errors", 27, inner - 60 - 24 - 54 - 20),
                              ("email subject", "Subject Re: Files for Thursday", 32, inner),
                              ("task 1", "Landing page copy (Due Fri)", 33, inner - 36 - 22 - 150),
                              ("task 3", "Launch video edit (Due Mon)", 33, inner - 36 - 22 - 30),
                              ("ledger row", "Northwind Studio", 34, 420),
                              ("notes 1", "Ship the pricing page by Friday", 34, inner - 34),
                              ("notes 2", "Sam sends the new logo files", 34, inner - 34),
                              ("notes 3", "Book the next call for Tuesday", 34, inner - 34)]:
        w = text_w(s, px)
        if w > avail:
            bad.append(("cards", f"{lab}: text {w:.0f}px wider than {avail:.0f}px"))
    return bad


def check_plan(plan, spec=None):
    spec = spec or load()
    ev = spec["ev"]
    tsx = TSX.read_text(encoding="utf-8") if TSX.exists() else ""
    st = static_issues(spec)
    res = []
    for name, t0, t1 in beats(spec):
        bad = []
        if "saas30.json" not in tsx:
            bad.append(("BLOCK", "Saas30.tsx does not read saas30.json (spec != code)"))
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
        for k in ("deploy", "fixed", "email", "tasks", "ledger", "total", "notes", "followup"):
            pass
        res.append((f"{name}@{t0:.1f}s", "BLOCK" if any(v == "BLOCK" for v, _ in bad) else "PASS", [m for _, m in bad]))
    # card events inside their rows
    byrow = {"build": ("deploy", "fixed"), "inbox": ("email", "draft"), "projects": ("tasks", "overdue"), "money": ("ledger", "total"), "content": ("onechat", "fan"), "calls": ("notes", "followup")}
    for i, (name, t0, t1) in enumerate(beats(spec)):
        if name in byrow:
            for k in byrow[name]:
                if not (t0 <= ev[k] <= t1 - 0.2):
                    lab, v, r = res[i]
                    res[i] = (lab, "BLOCK", r + [f"event {k}@{ev[k]} outside the row window"])
    return res


def beat_times(plan, per=3):
    spec = load()
    out = []
    for _, t0, t1 in beats(spec):
        out += [round(t0 + (t1 - t0) * f, 2) for f in (0.25, 0.55, 0.85)[:per]]
    return out
