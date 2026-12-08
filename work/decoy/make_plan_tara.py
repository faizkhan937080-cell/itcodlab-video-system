"""Popcorn decoy reel with Faiz's ElevenLabs 'Tara' voice (45.7 s, one file) -> plan. Run from repo root: python3 work/decoy/make_plan_tara.py
Voice is the master clock: scene times are warped (piecewise linear) so each scene starts when its voice segment starts.
Segment boundaries come from measured pauses in the file; word times inside a segment are proportional to character counts (flagged: no transcript tool ran)."""
import json
import sys
sys.path.insert(0, ".")
from pathlib import Path

C = json.load(open("remotion/src/components/decoy/decoy.json"))
EV0, FPS = C["ev"], 30
VOICE_FILE, VOICE_S = "assets/library/voice/decoy-tara.mp3", 45.714
END = 45.9
# segments of the voice file (start, end) measured from pauses: s1 hook, s2 agitation, s3 reveal, s4 proof, s5 extension, s6 loop line
SEG = [("s1", 0.0, 2.94), ("s2", 3.56, 11.07), ("s3", 11.58, 20.87), ("s4", 21.29, 31.67), ("s5", 31.96, 39.24), ("s6", 39.57, 45.40)]
SHOW = {
 "s1": "Multiplex ka MEDIUM popcorn ek TRAP hai",
 "s2": "Counter par khade hokar sochte ho na? Sirf ₹30 EXTRA mein LARGE mil raha hai SMART DEAL lagti hai",
 "s3": "Actually theatre wale woh MEDIUM tub KABHI BECHNA hi nahi chahte. Psychology mein isse DECOY EFFECT kehte hain jiska kaam sirf LARGE ko sasta dikhana hai",
 "s4": "Jab menu se Medium HATA DIYA gaya toh 70% logon ne SMALL liya. Par jaise hi ₹340 ka Medium WAPAS DAALA 82% log seedha LARGE uthane lage",
 "s5": "Aur yeh sirf popcorn nahi COFFEE cup sizes STREAMING plans aur PHONE STORAGE har jagah wahi middle DECOY laga hai",
 "s6": "Toh agli baar counter par SMART DEAL dikhe toh ek second RUKNA kyunki",
}
W = [0.0, EV0["cut2"], EV0["whip"], EV0["wipe"], EV0["s5"], EV0["back"], C["end"]]       # old scene starts
N = [0.0, 3.45, 11.45, 21.15, 31.8, 39.45, END]                                           # new scene starts (voice segment start minus a lead)
def wp(t):
    for i in range(len(W) - 1):
        if t <= W[i + 1] or i == len(W) - 2:
            return round(N[i] + (t - W[i]) * (N[i + 1] - N[i]) / (W[i + 1] - W[i]), 3)
ev = {k: ([wp(x) for x in v] if isinstance(v, list) else wp(v)) for k, v in EV0.items()}
def is_key(w):
    core = w.strip(".,?!")
    return (len(core) >= 2 and core.isupper()) or any(ch.isdigit() or ch == "₹" for ch in core)
caps = []
for sid, a, b in SEG:
    ws = SHOW[sid].split()
    tot = sum(len(w) + 1 for w in ws)
    cum, timed = 0, []
    for w in ws:
        t0 = a + (b - a) * cum / tot
        cum += len(w) + 1
        timed.append({"w": w.strip(".,?!"), "key": is_key(w), "t": round(t0, 3), "end": round(a + (b - a) * cum / tot, 3), "brk": w[-1] in ".,?!"})
    chunk = []
    for i, w in enumerate(timed):
        chunk.append(w)
        long2 = sum(len(c["w"]) for c in chunk) > 11
        if len(chunk) == 3 or (len(chunk) == 2 and long2) or w["brk"] or i == len(timed) - 1:
            caps.append({"s": chunk[0]["t"], "e": chunk[-1]["end"], "words": [{"w": c["w"], "key": c["key"], "t": c["t"]} for c in chunk]})
            chunk = []
for i in range(len(caps) - 1):
    caps[i]["e"] = min(caps[i]["e"], caps[i + 1]["s"])
SFX = "assets/library/sfx"
sf = []
def sfx(name, at, vol, dur=0.8):
    sf.append({"src": f"{SFX}/{name}.wav", "at_s": round(max(0.0, at), 3), "duration_s": dur, "role": "sfx", "volume": vol})
for dt in ev["tub"]:
    sfx("softpop", dt + 0.1, 0.3)
sfx("swish", ev["circle"], 0.3, 0.5)
sfx("whoosh", ev["cut2"], 0.28, 0.6)
sfx("ding", ev["badge"], 0.34)
sfx("softpop", ev["check"], 0.3)
sfx("whoosh", ev["whip"] - 0.12, 0.3, 0.6)
sfx("boom", ev["stamp"], 0.5, 1.0)
sfx("hit", ev["stamp"], 0.25, 0.5)
sfx("tick", ev["card"], 0.3, 0.1)
sfx("swish", ev["wipe"], 0.28, 0.5)
for k in range(14):
    sfx("tick", ev["bar1"] + k * 0.03, 0.14, 0.1)
for k in range(14):
    sfx("tick", ev["bar2"] + k * 0.032, 0.14, 0.1)
sfx("chime", ev["chime"], 0.32, 0.8)
for a in ev["cards"]:
    sfx("swish", a, 0.3, 0.5)
sfx("whoosh", ev["back"] - 0.1, 0.3, 0.6)
sfx("softpop", ev["handle"], 0.2)
voice = [{"src": VOICE_FILE, "at_s": 0.0, "trim_start_s": 0.0, "duration_s": round(VOICE_S, 3), "role": "voice", "volume": 1.0, "fade_in_s": 0.01, "fade_out_s": 0.15}]
duck = [{"from_s": a, "to_s": b, "gain": 0.55} for _, a, b in SEG]
music = {"src": "assets/library/music/groove-143.mp3", "at_s": 0, "duration_s": END, "role": "music", "volume": 0.09, "fade_in_s": 0.2, "fade_out_s": 0.05,
         "duck": duck + [{"from_s": N[5], "to_s": round(N[5] + 0.65, 2), "gain": 0.0}]}
plan = {"title": "Cinema popcorn decoy trap (Hinglish, Tara voice, editorial illustration style)", "fps": FPS, "orientation": "portrait", "width": 1080, "height": 1920,
        "scenes": [{"id": "s1", "duration_s": END, "template": "decoy", "props": {"caps": caps, "handle": "@integrityhospital", "ev": ev, "end": END}, "transition_in": {"type": "cut"}}],
        "captions": [], "audio": voice + [music] + sf, "audio_target_lufs": -14, "vignette": 0.0, "grain": False}
name = "decoy-tara"
times = [0.3, 0.9, 1.7, 2.8, 3.9, 5.2, 7.0, 9.0, 11.7, 12.6, 13.5, 15.0, 16.5, 18.0, 19.5, 21.4, 23.0, 25.2, 27.0, 29.0, 31.0, 32.6, 34.0, 36.0, 38.0, 39.8, 41.0, 43.0, 44.5, 45.8]
spec = {"name": name, "plan": f"{name}-plan.json", "seconds": END, "times": times, "cols": 6, "tile_w": 250}
d = Path("trigger/sample")
(d / f"{name}-plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
(d / f"{name}-spec.json").write_text(json.dumps(spec), encoding="utf-8")
print(name, "captions", len(caps), "sfx", len(sf), "events", {k: ev[k] for k in ("whip", "wipe", "s5", "back", "handle", "dip")})
