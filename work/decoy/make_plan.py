"""Popcorn decoy reel -> one-scene 'decoy' plan + voice pieces + captions + sfx. Run from repo root:
python3 work/decoy/make_plan.py <voice-name> '<SEG json [[id,start,end],...]>' | est
Word times inside a segment are proportional to character counts (no per-word timing: flagged)."""
import json
import sys
sys.path.insert(0, ".")
from pathlib import Path

VOICE = sys.argv[1]
S = json.load(open("work/decoy/script-v1.json", encoding="utf-8"))["segments"]
EST = sys.argv[2] == "est"
SEG = [[s["id"], 0.0, round(0.34 * len(s["text"].split()) + 0.25, 2)] for s in S] if EST else json.loads(sys.argv[2])
C = json.load(open("remotion/src/components/decoy/decoy.json"))
EV, END, FPS = C["ev"], C["end"], 30
assert len(SEG) == len(S)
sched, prev = [], 0.0
for s, (sid, a, b) in zip(S, SEG):
    d = b - a
    at = max(s["at"], prev + 0.08)
    sched.append({"id": sid, "show": s["show"], "src_a": a, "d": d, "at": round(at, 3), "late": round(at - s["at"], 2)})
    prev = at + d
voice = [] if EST else [{"src": f"output/voice/{VOICE}/{VOICE}.wav", "at_s": x["at"], "trim_start_s": round(max(0, x["src_a"] - 0.03), 3), "duration_s": round(x["d"] + 0.1, 3),
                        "role": "voice", "volume": 1.0, "fade_in_s": 0.015, "fade_out_s": 0.05} for x in sched]
def is_key(w):
    core = w.strip(".,?!")
    return (len(core) >= 2 and core.isupper()) or any(ch.isdigit() or ch == "₹" for ch in core)
caps = []
for x in sched:
    ws = x["show"].split()
    tot = sum(len(w) + 1 for w in ws)
    cum, timed = 0, []
    for w in ws:
        t0 = x["at"] + x["d"] * cum / tot
        cum += len(w) + 1
        timed.append({"w": w.strip(".,?!"), "key": is_key(w), "t": round(t0, 3), "end": round(x["at"] + x["d"] * cum / tot, 3), "brk": w[-1] in ".,?!"})
    chunk = []
    for i, w in enumerate(timed):
        chunk.append(w)
        long2 = sum(len(c["w"]) for c in chunk) > 11
        if len(chunk) == 3 or (len(chunk) == 2 and long2) or w["brk"] or i == len(timed) - 1:
            caps.append({"s": chunk[0]["t"], "e": chunk[-1]["end"], "words": [{"w": c["w"], "key": c["key"], "t": c["t"]} for c in chunk]})
            chunk = []
for i in range(len(caps) - 1):          # no overlap: a chunk ends when the next starts
    caps[i]["e"] = min(caps[i]["e"], caps[i + 1]["s"])
SFX = "assets/library/sfx"
sf = []
def sfx(name, at, vol, dur=0.8):
    sf.append({"src": f"{SFX}/{name}.wav", "at_s": round(max(0.0, at), 3), "duration_s": dur, "role": "sfx", "volume": vol})
for dt in EV["tub"]:
    sfx("softpop", dt + 0.1, 0.3)
sfx("swish", EV["circle"], 0.3, 0.5)
sfx("whoosh", EV["cut2"], 0.28, 0.6)
sfx("ding", EV["badge"], 0.34)
sfx("softpop", EV["check"], 0.3)
sfx("whoosh", EV["whip"] - 0.12, 0.3, 0.6)
sfx("boom", EV["stamp"], 0.5, 1.0)
sfx("hit", EV["stamp"], 0.25, 0.5)
sfx("tick", EV["card"], 0.3, 0.1)
sfx("swish", EV["wipe"], 0.28, 0.5)
for k in range(0, 14):
    sfx("tick", EV["bar1"] + k * 0.03, 0.14, 0.1)
for k in range(0, 14):
    sfx("tick", EV["bar2"] + k * 0.032, 0.14, 0.1)
sfx("chime", EV["chime"], 0.32, 0.8)
for a in EV["cards"]:
    sfx("swish", a, 0.3, 0.5)
sfx("whoosh", EV["back"] - 0.1, 0.3, 0.6)
sfx("softpop", EV["handle"], 0.2)
duck = [{"from_s": x["at"], "to_s": round(x["at"] + x["d"], 2), "gain": 0.55} for x in sched]
music = {"src": "assets/library/music/groove-143.mp3", "at_s": 0, "duration_s": END, "role": "music", "volume": 0.09, "fade_in_s": 0.2, "fade_out_s": 0.05, "duck": duck + [{"from_s": 31.5, "to_s": 32.15, "gain": 0.0}]}
plan = {"title": "Cinema popcorn decoy trap (Hinglish, loopable 36 s, editorial illustration style)", "fps": FPS, "orientation": "portrait", "width": 1080, "height": 1920,
        "scenes": [{"id": "s1", "duration_s": END, "template": "decoy", "props": {"caps": caps, "handle": "@integrityhospital"}, "transition_in": {"type": "cut"}}],
        "captions": [], "audio": voice + [music] + sf, "audio_target_lufs": -14, "vignette": 0.0, "grain": False}
name = "decoy-est" if EST else "decoy-full"
times = [0.3, 0.9, 1.6, 2.6, 3.6, 4.4, 5.4, 7.4, 8.9, 9.4, 10.3, 11.6, 12.4, 13.6, 15.4, 16.6, 17.2, 18.8, 21.0, 21.8, 23.2, 24.6, 25.6, 27.4, 29.2, 31.0, 32.0, 33.6, 35.0, 35.9]
spec = {"name": name, "plan": f"{name}-plan.json", "seconds": END, "times": times, "cols": 6, "tile_w": 250}
d = Path("trigger/sample")
(d / f"{name}-plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
(d / f"{name}-spec.json").write_text(json.dumps(spec), encoding="utf-8")
print(name, "captions", len(caps), "sfx", len(sf), "voice pieces", len(voice))
for x in sched:
    if x["late"] > 0.4:
        print("LATE", x["id"], x["late"], "s after its window start")
print("voice ends", round(prev, 2), "of", END)
