"""No Added Sugar label trap reel (Tara voice 58.67 s) -> plan+spec. Run from repo root. Scenes = measured voice pauses mapped by word counts (no transcript tool ran)."""
import json
from pathlib import Path
FPS, END, VOICE_S = 30, 58.9, 58.671
VOICE_FILE = "assets/library/voice/sugartrap-tara.mp3"
SC = [0.0, 7.0, 14.15, 20.65, 29.6, 38.7, 47.6, 54.05, END]
CH = {1: [(0.06, 3.09), (4.4, 6.66)], 2: [(7.14, 9.41), (9.81, 13.79)], 3: [(14.27, 19.07), (19.44, 20.43)], 4: [(20.78, 23.42), (23.76, 29.3)],
      5: [(29.76, 31.25), (31.62, 38.37)], 6: [(38.82, 42.66), (43.02, 46.27)], 7: [(47.73, 48.38), (48.82, 50.56), (50.99, 53.82)], 8: [(54.18, 58.53)]}
SHOW = {
 1: "Pack ke front par likha NO ADDED SUGAR aksar sabse bada LABEL TRAP hota hai",
 2: "HEALTHY ZERO SUGAR FIT CHOICE yeh bade-bade claims dekh kar hum bina soche turant TRUST kar lete hain",
 3: "Par pack ko 180 degree palto toh peeche chhupa milta hai ek asli naam MALTODEXTRIN",
 4: "Normal chini ka Glycemic Index 65 hota hai jabki MALTODEXTRIN ka 105 se zyada yani chini se bhi tez blood sugar SPIKE",
 5: "Aur usse bhi bada LOOPHOLE legal rounding rule se 0.49 gram per serving ko companies seedha 0 GRAM print kar deti hain",
 6: "Isliye agli baar peeche label par yeh teen naam zaroor CHECK karein MALTODEXTRIN LIQUID GLUCOSE aur FRUIT CONCENTRATE",
 7: "Yaad rakhein front pack sirf MARKETING hai asli sach hamesha BACK LABEL par likha hota hai",
 8: "Aise hi science-backed health facts ke liye abhi INTEGRITY HOSPITAL ko FOLLOW karein",
}
EXTRA_KEY = {"0.49"}
def at_speech(chunks, f):
    tot = sum(b - a for a, b in chunks); x = f * tot
    for a, b in chunks:
        if x <= b - a: return a + x
        x -= b - a
    return chunks[-1][1]
caps = []
for n in range(1, 9):
    ws = SHOW[n].split(); tot = sum(len(w) + 1 for w in ws); cum = 0; timed = []
    for w in ws:
        f0 = cum / tot; cum += len(w) + 1; f1 = cum / tot
        timed.append({"w": w, "key": (w.isupper() and len(w) >= 2) or w in EXTRA_KEY or (w.isdigit() and len(w) >= 2), "t": round(at_speech(CH[n], f0), 3), "end": round(at_speech(CH[n], f1), 3)})
    chunk = []
    for i, w in enumerate(timed):
        chunk.append(w)
        if len(chunk) == 3 or (len(chunk) == 2 and sum(len(c["w"]) for c in chunk) > 12) or i == len(timed) - 1:
            caps.append({"s": chunk[0]["t"], "e": chunk[-1]["end"], "words": [{"w": c["w"], "key": c["key"], "t": c["t"]} for c in chunk]}); chunk = []
for i in range(len(caps) - 1): caps[i]["e"] = min(caps[i]["e"], caps[i + 1]["s"])
sf = []
def sfx(name, at, vol, dur=0.8): sf.append({"src": f"assets/library/sfx/{name}.wav", "at_s": round(max(0.0, at), 3), "duration_s": dur, "role": "sfx", "volume": vol})
def A(i, f): return SC[i - 1] + f * (SC[i] - SC[i - 1])   # scene i is 1-based
sfx("whoosh", 0.1, 0.28, 0.6); sfx("swish", A(1, 0.35), 0.3, 0.5); sfx("hit", A(1, 0.58), 0.3, 0.5)
sfx("whoosh", SC[1] - 0.05, 0.3, 0.6)
for f in (0.16, 0.3, 0.44): sfx("softpop", A(2, f), 0.3)
sfx("swish", A(2, 0.5), 0.3, 0.5)
sfx("whoosh", SC[2] - 0.05, 0.3, 0.6); sfx("tick", A(3, 0.74), 0.3, 0.1); sfx("boom", A(3, 0.88), 0.4, 1.0); sfx("hit", A(3, 0.88), 0.25, 0.5)
sfx("swish", SC[3] - 0.05, 0.3, 0.5)
for k in range(8): sfx("tick", A(4, 0.16) + k * 0.06, 0.14, 0.1)
for k in range(8): sfx("tick", A(4, 0.44) + k * 0.06, 0.14, 0.1)
sfx("ding", A(4, 0.74), 0.3)
sfx("whoosh", SC[4] - 0.05, 0.3, 0.6); sfx("tick", A(5, 0.05), 0.25, 0.1); sfx("chime", A(5, 0.3), 0.28); sfx("softpop", A(5, 0.5), 0.28); sfx("tick", A(5, 0.78), 0.3, 0.1); sfx("boom", A(5, 0.9), 0.35, 1.0)
sfx("whoosh", SC[5] - 0.05, 0.3, 0.6)
for f in (0.1, 0.5, 0.68): sfx("softpop", A(6, f), 0.3); sfx("chime", A(6, f) + 0.2, 0.18)
sfx("whoosh", SC[6] - 0.05, 0.3, 0.6); sfx("swish", A(7, 0.0), 0.28, 0.5); sfx("chime", A(7, 0.78), 0.3)
sfx("whoosh", SC[7] - 0.05, 0.3, 0.6); sfx("softpop", A(8, 0.55), 0.25); sfx("tick", A(8, 0.85), 0.3, 0.1); sfx("chime", A(8, 0.85) + 0.2, 0.32)
voice = [{"src": VOICE_FILE, "at_s": 0.0, "trim_start_s": 0.0, "duration_s": VOICE_S, "role": "voice", "volume": 1.0, "fade_in_s": 0.01, "fade_out_s": 0.15}]
duck = [{"from_s": a, "to_s": b, "gain": 0.55} for n in CH for a, b in CH[n]]
music = {"src": "assets/library/music/groove-143.mp3", "at_s": 0, "duration_s": END, "role": "music", "volume": 0.09, "fade_in_s": 0.2, "fade_out_s": 0.6, "duck": duck + [{"from_s": 47.6, "to_s": 48.1, "gain": 0.0}]}
plan = {"title": "The 'No Added Sugar' label trap (Hinglish, Tara voice, Integrity Hospital)", "fps": FPS, "orientation": "portrait", "width": 1080, "height": 1920,
        "scenes": [{"id": "s1", "duration_s": END, "template": "sugartrap", "props": {"caps": caps, "sc": SC, "logo": "assets/library/logos/integrity.png"}, "transition_in": {"type": "cut"}}],
        "captions": [], "audio": voice + [music] + sf, "audio_target_lufs": -14, "vignette": 0.0, "grain": False}
name = "sugartrap-tara"
times = [0.5, 2.0, 3.6, 5.5, 7.6, 9.2, 11.0, 13.0, 15.0, 17.5, 19.6, 21.5, 24.0, 26.5, 28.5, 30.5, 32.5, 35.0, 37.0, 39.5, 41.5, 44.0, 46.0, 48.5, 50.5, 52.5, 54.5, 56.0, 57.5, 58.7]
spec = {"name": name, "plan": f"{name}-plan.json", "seconds": END, "times": times, "cols": 6, "tile_w": 250}
d = Path("trigger/sample")
(d / f"{name}-plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
(d / f"{name}-spec.json").write_text(json.dumps(spec), encoding="utf-8")
print(name, "captions", len(caps), "sfx", len(sf))
