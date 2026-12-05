"""Compose the clay reel: shot stills (A/B held poses) + voice timings -> 720x1280 24fps mp4 with yellow serif subtitles + end card.
python -m scripts.clay_compose --frames DIR --voice voice.mp3 --voice-json voice.json --logo logo.png --out pack/"""
import argparse, json, shutil, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from .clay import reel

W, H, FPS, HOLD = 720, 1280, 24, 4          # image held 4 frames (6 Hz boil between A and B)
YEL, EDGE = (255, 212, 59), (40, 24, 8)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

def chunks(text):
    ws = text.replace(",", "").replace(".", "").replace("!", "").split(); out, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) >= 3 or (len(cur) == 2 and len(" ".join(cur)) > 13): out.append(cur); cur = []
    if cur: out.append(cur)
    if len(out) > 1 and len(out[-1]) == 1:
        last = out.pop(); out[-1] = out[-1] + last
    return [" ".join(c) for c in out]

def sub(img, text, y):
    d = ImageDraw.Draw(img); size = 78
    while True:
        f = ImageFont.truetype(FONT, size)
        w = d.textlength(text, font=f)
        if w <= W - 70 or size < 40: break
        size -= 4
    d.text(((W - w) / 2, y), text, font=f, fill=YEL, stroke_width=7, stroke_fill=EDGE)
    return img

def pill(img, y):
    d = ImageDraw.Draw(img); f = ImageFont.truetype(FONT, 54); t = "Comment CHECK"
    w = d.textlength(t, font=f); x0 = (W - w) / 2 - 38
    d.rounded_rectangle([x0, y, x0 + w + 76, y + 92], radius=46, fill=YEL, outline=EDGE, width=5)
    d.text((x0 + 38, y + 13), t, font=f, fill=EDGE)
    return img

def main():
    p = argparse.ArgumentParser()
    for k in ("frames", "voice", "voice-json", "logo", "out"): p.add_argument("--" + k, required=True)
    a = p.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    vj = json.loads(Path(a.voice_json).read_text(encoding="utf-8")); seg = {s["id"]: s for s in vj["segments"]}
    logo = Image.open(a.logo).convert("RGBA"); lw = 430; logo = logo.resize((lw, int(logo.height * lw / logo.width)))
    shots = reel.SHOTS; starts = [0.0] + [seg[f"s{s['id']}"]["start_s"] for s in shots[1:]]
    total = seg[f"s{shots[-1]['id']}"]["end_s"] + 2.2
    ends = starts[1:] + [total]
    tmp = Path(tempfile.mkdtemp(prefix="clay-")); n = 0
    base = {(s["id"], v): Image.open(Path(a.frames) / f"shot{s['id']:02d}_{'AB'[v]}.png").convert("RGB").resize((W, H)) for s in shots for v in (0, 1)}
    for i, s in enumerate(shots):
        sg = seg[f"s{s['id']}"]; cs = chunks(s["text"]); t0, t1 = starts[i], ends[i]
        tot = sum(len(c) for c in cs); bounds = []; acc = sg["start_s"]
        for c in cs: bounds.append(acc); acc += (sg["end_s"] - sg["start_s"]) * len(c) / tot
        nf = max(1, round((t1 - t0) * FPS)); cache = {}
        for f in range(nf):
            t = t0 + f / FPS; v = (f // HOLD) % 2
            ci = max([k for k, b in enumerate(bounds) if b <= t] or [0])
            show_text = t <= sg["end_s"] + 0.25
            show_pill = bool(s.get("end")) and t >= sg["start_s"] + 0.2
            key = (v, ci, show_text, show_pill)
            if key not in cache:
                im = base[(s["id"], v)].copy()
                if s.get("end"):
                    im.paste(logo, ((W - lw) // 2, 70), logo)
                    if show_pill: pill(im, 1060)
                if show_text: sub(im, cs[ci], 840)
                cache[key] = im
            cache[key].save(tmp / f"f{n:05d}.jpg", quality=92); n += 1
    mp4 = out / "clay_reel.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", str(tmp / "f%05d.jpg"), "-i", a.voice, "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", str(mp4)], check=True)
    ths = [base[(s["id"], 0)].resize((180, 320)) for s in shots]; cols = 9; rows = (len(ths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 180, rows * 320))
    for i, t in enumerate(ths): sheet.paste(t, ((i % cols) * 180, (i // cols) * 320))
    sheet.save(out / "collage.jpg", quality=85)
    for s in shots: shutil.copy(Path(a.frames) / f"shot{s['id']:02d}_A.png", out / f"shot{s['id']:02d}.png") if False else None
    print("DONE", mp4, n, "frames", round(total, 1), "s")

if __name__ == "__main__": main()
