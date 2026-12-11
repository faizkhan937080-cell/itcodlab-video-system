"""Blood report trap reel (Tara voice, 50.7 s) -> plan+spec. Run from repo root: python3 work/bloodtrap_plan.py
Scene boundaries = measured voice pauses (no transcript tool ran); word times proportional to characters over the scene's speech chunks."""
import json
from pathlib import Path
FPS, END, VOICE_S = 30, 50.9, 50.678
VOICE_FILE = "assets/library/voice/bloodtrap-tara.mp3"
SC = [0.0, 6.4, 13.3, 26.3, 35.1, 43.2, END]
CH = {  # voice speech chunks per scene
 1: [(0.1, 2.96), (4.24, 5.84)],
 2: [(6.56, 9.04), (9.34, 10.62), (10.96, 13.06)],
 3: [(13.46, 15.82), (16.22, 18.99), (19.44, 26.06)],
 4: [(26.46, 29.84), (30.22, 32.45), (32.86, 34.83)],
 5: [(35.23, 39.1), (39.47, 41.26), (41.58, 42.93)],
 6: [(43.36, 45.63), (46.02, 50.45)],
}
SHOW = {
 1: "Aapki blood sugar report NORMAL aayi hai phir bhi aap KHATRE mein ho sakte hain",
 2: "Subah khaali pet FASTING test karwaya score 98 aaya aur aapne socha SAB BILKUL theek hai",
 3: "Par yeh ek bada ILLUSION hai Fasting test sirf ek subah ki PHOTO dikhata hai jabki asli sach chhupa hota hai HbA1c test mein jo aapke poore 90 DIN ki MOVIE dikhata hai",
 4: "Ek din halka khaana kha kar Fasting score toh NORMAL aa sakta hai par 3 mahine ke SILENT SPIKES sirf HbA1c pakadta hai",
 5: "Agar khane ke baad BHARI NEEND aati hai gardan par KAALA-PAN hai ya pet ki CHARBI kam nahi ho rahi toh yeh SILENT WARNINGS hain",
 6: "Sirf ek normal report par BHAROSA MAT KARNA Aise hi doctor-backed health facts ke liye abhi INTEGRITY HOSPITAL ko FOLLOW karein",
}
EXTRA_KEY = {"HbA1c"}
def at_speech(chunks, f):  # f in 0..1 of speech time -> absolute seconds
    tot = sum(b - a for a, b in chunks); x = f * tot
    for a, b in chunks:
        if x <= b - a: return a + x
        x -= b - a
    return chunks[-1][1]
caps = []
for n in range(1, 7):
    ws = SHOW[n].split(); tot = sum(len(w) + 1 for w in ws); cum = 0; timed = []
    for w in ws:
        f0 = cum / tot; cum += len(w) + 1; f1 = cum / tot
        core = w.strip(".,?!")
        timed.append({"w": core, "key": (core.isupper() and len(core) >= 2) or core in EXTRA_KEY or (core.isdigit() and len(core) >= 2), "t": round(at_speech(CH[n], f0), 3), "end": round(at_speech(CH[n], f1), 3)})
    chunk = []
    for i, w in enumerate(timed):
        chunk.append(w)
        if len(chunk) == 3 or (len(chunk) == 2 and sum(len(c["w"]) for c in chunk) > 12) or i == len(timed) - 1:
            caps.append({"s": chunk[0]["t"], "e": chunk[-1]["end"], "words": [{"w": c["w"], "key": c["key"], "t": c["t"]} for c in chunk]}); chunk = []
for i in range(len(caps) - 1): caps[i]["e"] = min(caps[i]["e"], caps[i + 1]["s"])
sf = []
def sfx(name, at, vol, dur=0.8): sf.append({"src": f"assets/library/sfx/{name}.wav", "at_s": round(max(0.0, at), 3), "duration_s": dur, "role": "sfx", "volume": vol})
def A(i, f): return SC[i] + f * (SC[i + 1] - SC[i])
sfx("softpop", 0.1, 0.3); sfx("ding", A(0, 0.1), 0.25); sfx("swish", A(0, 0.64), 0.3, 0.5); sfx("boom", A(0, 0.66), 0.22, 0.8)
sfx("whoosh", SC[1] - 0.05, 0.3, 0.6)
for k in range(8): sfx("tick", A(1, 0.08) + k * 0.06, 0.14, 0.1)
sfx("chime", A(1, 0.52), 0.3); sfx("softpop", A(1, 0.35), 0.25)
sfx("swish", SC[2] - 0.05, 0.3, 0.5); sfx("hit", A(2, 0.2), 0.4, 0.5); sfx("boom", A(2, 0.2), 0.4, 1.0); sfx("whoosh", A(2, 0.4), 0.28, 0.6)
for k in range(14): sfx("tick", A(2, 0.62) + k * 0.28, 0.12, 0.1)
sfx("softpop", A(2, 0.78), 0.28)
sfx("whoosh", SC[3] - 0.05, 0.3, 0.6); sfx("softpop", SC[3] + 0.1, 0.25); sfx("softpop", A(3, 0.4), 0.25)
for f in (0.6, 0.69, 0.78): sfx("ding", A(3, f), 0.28)
for k in range(10): sfx("tick", A(3, 0.5) + k * 0.1, 0.12, 0.1)
for f in (0.0, 0.52, 0.79): sfx("swish", A(4, f), 0.3, 0.5)
sfx("tick", A(4, 0.2), 0.2, 0.1); sfx("tick", A(4, 0.64), 0.2, 0.1)
sfx("whoosh", SC[5] - 0.1, 0.3, 0.6); sfx("softpop", A(5, 0.5), 0.25); sfx("chime", A(5, 0.82) + 0.25, 0.32); sfx("tick", A(5, 0.82), 0.3, 0.1)
voice = [{"src": VOICE_FILE, "at_s": 0.0, "trim_start_s": 0.0, "duration_s": VOICE_S, "role": "voice", "volume": 1.0, "fade_in_s": 0.01, "fade_out_s": 0.15}]
duck = [{"from_s": a, "to_s": b, "gain": 0.55} for n in CH for a, b in CH[n]]
music = {"src": "assets/library/music/groove-143.mp3", "at_s": 0, "duration_s": END, "role": "music", "volume": 0.09, "fade_in_s": 0.2, "fade_out_s": 0.6, "duck": duck + [{"from_s": 43.2, "to_s": 43.8, "gain": 0.0}]}
plan = {"title": "The NORMAL blood report trap (Hinglish, Tara voice, Integrity Hospital)", "fps": FPS, "orientation": "portrait", "width": 1080, "height": 1920,
        "scenes": [{"id": "s1", "duration_s": END, "template": "bloodtrap", "props": {"caps": caps, "sc": SC, "logo": "assets/library/logos/integrity.png"}, "transition_in": {"type": "cut"}}],
        "captions": [], "audio": voice + [music] + sf, "audio_target_lufs": -14, "vignette": 0.0, "grain": False}
name = "bloodtrap-tara"
times = [0.4, 1.5, 2.8, 4.6, 5.6, 7.2, 8.6, 10.2, 12.4, 14.0, 15.6, 17.5, 19.6, 22.0, 24.5, 27.0, 29.5, 31.5, 33.5, 35.8, 37.5, 39.5, 41.5, 43.8, 45.5, 47.0, 48.5, 49.5, 50.2, 50.8]
spec = {"name": name, "plan": f"{name}-plan.json", "seconds": END, "times": times, "cols": 6, "tile_w": 250}
d = Path("trigger/sample")
(d / f"{name}-plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
(d / f"{name}-spec.json").write_text(json.dumps(spec), encoding="utf-8")
print(name, "captions", len(caps), "sfx", len(sf))
