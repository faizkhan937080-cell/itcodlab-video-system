"""Integrity Hospital health-test explainer -> one-scene 'health30' plan + voice pieces + captions + sfx. Run from repo root:
python3 work/health30/make_plan.py <voice-name> '<SEG json [[id,start,end],...]>' [montage]
SEG 'est' = estimated durations (silent look-test). Voice pieces are cut from the one voice wav and placed at the script times
(never earlier than the previous piece ends). Word times inside a segment are proportional to character counts (no per-word timing: flagged)."""
import json
import sys
sys.path.insert(0, ".")
from pathlib import Path

VOICE = sys.argv[1]
S = json.load(open("work/health30/script-v1.json", encoding="utf-8"))["segments"]
SEG = [[s["id"], 0.0, round(0.36 * len(s["text"].split()) + 0.25, 2)] for s in S] if sys.argv[2] == "est" else json.loads(sys.argv[2])
MONTAGE = len(sys.argv) > 3 and sys.argv[3] == "montage"
FPS = 60
C = json.load(open("remotion/src/components/health30/health30.json"))
EV, ROWS = C["ev"], C["rows"]
assert len(SEG) == len(S)
outs = [R["in"] - 0.1 for R in ROWS[1:]]
sched, prev = [], 0.0
SKIP = {"s5", "s7", "s13"}   # lines cut for time (voice is 152 wpm, slots are fixed): the cards already say them
for s, (sid, a, b) in zip(S, SEG):
    if sid in SKIP and sys.argv[2] != "est":
        continue
    d = b - a
    at = max(s["at"], prev + 0.08)
    sched.append({"id": sid, "text": s["text"], "src_a": a, "d": d, "at": round(at, 3), "late": round(at - s["at"], 2)})
    prev = at + d
END = EV["end"]
voice = [{"src": f"output/voice/{VOICE}/{VOICE}.wav", "at_s": x["at"], "trim_start_s": round(max(0, x["src_a"] - 0.03), 3), "duration_s": round(x["d"] + 0.1, 3),
          "role": "voice", "volume": 1.0, "fade_in_s": 0.015, "fade_out_s": 0.05} for x in sched] if sys.argv[2] != "est" else []
# ---- captions: pill words by time (first "thirty", "row." in s1, "hormone" in s8, "body." and "CHECK" in s14)
KEYSPEC = {("s1", "thirty"): "30", ("s1", "row."): None, ("s8", "hormone:"): None, ("s14", "body."): None, ("s14", "CHECK."): None}
caps, key_at = [], []
for x in sched:
    ws = x["text"].split()
    tot = sum(len(w) + 1 for w in ws)
    cum, words, brk = 0, [], []
    for i, w in enumerate(ws):
        t0 = x["at"] + x["d"] * cum / tot
        cum += len(w) + 1
        shown = w
        if (x["id"], w.lower()) in (("s1b", "thirty"),):
            shown = "30"
        words.append({"text": shown, "start_s": round(t0, 3), "end_s": round(x["at"] + x["d"] * cum / tot, 3)})
        if (x["id"], w if w != "Thirty" else "thirty") in {("s1b", "thirty"), ("s1b", "row."), ("s8", "hormone:"), ("s14", "body."), ("s14", "CHECK.")}:
            key_at.append(round(t0, 3))
        n_since = i - (brk[-1] + 1 if brk else -1) + 1
        if (w.endswith((",", ":", ".")) and n_since >= 2 and i < len(ws) - 1) or (n_since >= 5 and i < len(ws) - 1):
            brk.append(i)
    caps.append({"text": x["text"], "start_s": words[0]["start_s"], "end_s": words[-1]["end_s"], "words": words, "breaks": brk})
assert len(key_at) == 5, key_at
cap_style = {"look": "health", "y": L if (L := C["layout"]["caption_y"]) else 0.71, "fontSize": 88, "max_width": 0.92, "key_at": key_at, "combine_ms": 1200, "hold_ms": 500}
SFX = "assets/library/sfx"
sf = []
def sfx(name, at, vol, dur=0.8):
    sf.append({"src": f"{SFX}/{name}.wav", "at_s": round(max(0.0, at), 3), "duration_s": dur, "role": "sfx", "volume": vol})
sfx("boom", EV["burst"] + 0.02, 0.5, 1.2)
for dt in (0.1, 0.2, 0.32, 0.46):
    sfx("softpop", EV["burst"] + dt, 0.28)
sfx("swish", EV["snap"] - 0.05, 0.3, 0.5)
for dt in (0.05, 0.12, 0.2):
    sfx("softpop", EV["snap"] + dt, 0.26)
sfx("swish", EV["hl"] - 0.02, 0.22, 0.5)
sfx("softpop", EV["hl_jump"], 0.33)
sfx("swish", EV["collapse"], 0.25, 0.5)
for a in [x for R in ROWS for x in R["acts"]]:
    sfx("softpop", a, 0.4)
for o in outs:
    sfx("whoosh", o, 0.2, 0.6)
sfx("whoosh", EV["finale"] - 0.05, 0.22, 0.6)
for k in ("report", "heart", "gut", "bio", "consult", "fan", "annual", "pill"):
    sfx("swish", EV[k], 0.18, 0.5)
sfx("ding", EV["fixed"] + 0.05, 0.33)
sfx("softpop", EV["clear"], 0.38)
n = 72
for k in range(0, n, 3):
    sfx("tick", EV["typing"][0] + (EV["typing"][1] - EV["typing"][0]) * k / n, 0.13, 0.1)
for t in EV["count"]:
    sfx("tick", t + 0.05, 0.2, 0.1)
sfx("chime", EV["total"] + 0.05, 0.3, 0.8)
sfx("softpop", EV["flag"], 0.3)
sfx("ding", EV["doctor"] + 0.05, 0.3)
sfx("hit", EV["flash"], 0.22, 0.5)
sfx("whoosh", EV["sweep"], 0.22, 0.6)
for t in EV["type"]:
    sfx("tick", t, 0.26, 0.1)
sfx("ding", EV["post"], 0.3)
music = {"src": "assets/library/music/groove-143.mp3", "at_s": 0, "duration_s": END, "role": "music", "volume": 0.08, "fade_in_s": 0.4, "fade_out_s": 1.8,
         "duck": [{"from_s": x["at"], "to_s": round(x["at"] + x["d"], 2), "gain": 0.6} for x in sched]}
base = {"title": "Integrity Hospital - 30 health tests, 6 rows (clinical 2.5D explainer)", "fps": FPS, "orientation": "portrait", "width": 1080, "height": 1920}
d = Path("trigger/sample")
if MONTAGE:
    pieces = [(0.0, 7.2), (11.3, 3.6), (19.8, 2.6), (25.4, 1.8), (31.0, 3.4), (38.4, 2.0), (45.6, 2.6), (47.9, 6.1)]
    scenes = [{"id": f"s{i + 1}", "duration_s": dd, "template": "health30", "props": {"t0": a, "end_s": END}, "transition_in": {"type": "cut"}} for i, (a, dd) in enumerate(pieces)]
    plan = {**base, "scenes": scenes, "captions": [], "audio": [{"src": "assets/library/music/groove-143.mp3", "at_s": 0, "duration_s": sum(p[1] for p in pieces), "role": "music", "volume": 0.08}], "vignette": 0.0, "grain": False, "audio_target_lufs": -14}
    want = [0.8, 1.7, 3.0, 3.9, 5.2, 6.5, 12.0, 13.6, 14.4, 20.9, 21.8, 25.9, 26.6, 31.8, 33.0, 34.0, 38.9, 39.8, 46.3, 47.6, 48.2, 49.0, 49.6, 50.6, 53.2]
    mp, cum, times = [], 0.0, []
    for a, dd in pieces:
        mp.append((a, a + dd, cum))
        cum += dd
    for tt in want:
        for a, b, c0 in mp:
            if a <= tt < b:
                times.append(round(c0 + tt - a, 2))
                break
    name = "health30-sample"
    spec = {"name": name, "plan": f"{name}-plan.json", "seconds": round(cum, 2), "times": times, "cols": 5, "tile_w": 270}
else:
    scenes = [{"id": "s1", "duration_s": END, "template": "health30", "props": {"end_s": END}, "transition_in": {"type": "cut"}}]
    plan = {**base, "scenes": scenes, "captions": caps, "caption_style": cap_style, "audio": voice + [music] + sf, "audio_target_lufs": -14, "vignette": 0.0, "grain": False}
    name = "health30-full" if sys.argv[2] != "est" else "health30-est"
    times = [0.4, 0.9, 1.6, 3.0, 4.0, 5.0, 6.0, 6.7, 9.0, 12.4, 13.0, 14.5, 17.0, 20.2, 21.8, 24.0, 26.2, 29.0, 32.4, 34.2, 36.8, 39.4, 42.0, 46.8, 47.7, 49.0, 49.5, 50.4, 52.0, 53.0, 53.9]
    spec = {"name": name, "plan": f"{name}-plan.json", "seconds": END, "times": times, "cols": 6, "tile_w": 250}
(d / f"{name}-plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
(d / f"{name}-spec.json").write_text(json.dumps(spec), encoding="utf-8")
print(name, "fps", FPS, "captions", len(caps), "sfx", len(sf), "voice pieces", len(voice), "key_at", key_at)
for x in sched:
    if x["late"] > 0.5:
        print("LATE", x["id"], x["late"], "s after its beat")
print("voice ends", round(prev, 2))
