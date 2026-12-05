"""ITCODLAB /ai SaaS tile explainer -> one-scene 'saas30' plan + voice pieces + captions + sfx. Run:
python3 work/saas30/make_plan.py <voice-name> '<SEG json [[id,start,end],...]>' [montage]
Voice pieces are cut from the one voice wav and placed at the script times (never earlier than the previous piece ends).
Word times inside a segment are proportional to character counts (no per-word timing: flagged in the report)."""
import json
import sys
sys.path.insert(0, ".")
from pathlib import Path

VOICE, SEG = sys.argv[1], json.loads(sys.argv[2])
MONTAGE = len(sys.argv) > 3 and sys.argv[3] == "montage"
FPS = 60
S = json.load(open("work/saas30/script-v1.json", encoding="utf-8"))["segments"]
C = json.load(open("remotion/src/components/saas30/saas30.json"))
EV, ROWS = C["ev"], C["rows"]
assert len(SEG) == len(S)
outs = [R["in"] - 0.1 for R in ROWS[1:]]
# ---- voice schedule
sched, prev = [], 0.0
for s, (sid, a, b) in zip(S, SEG):
    d = b - a
    at = max(s["at"], prev + 0.08)
    sched.append({"id": sid, "text": s["text"], "src_a": a, "d": d, "at": round(at, 3), "late": round(at - s["at"], 2)})
    prev = at + d
END = EV["end"]
voice = [{"src": f"output/voice/{VOICE}/{VOICE}.wav", "at_s": x["at"], "trim_start_s": round(max(0, x["src_a"] - 0.03), 3), "duration_s": round(x["d"] + 0.1, 3),
          "role": "voice", "volume": 1.0, "fade_in_s": 0.015, "fade_out_s": 0.05} for x in sched]
# ---- captions
caps = []
for x in sched:
    ws = x["text"].split()
    tot = sum(len(w) + 1 for w in ws)
    cum, words, brk = 0, [], []
    for i, w in enumerate(ws):
        t0 = x["at"] + x["d"] * cum / tot
        cum += len(w) + 1
        words.append({"text": w, "start_s": round(t0, 3), "end_s": round(x["at"] + x["d"] * cum / tot, 3)})
        n_since = i - (brk[-1] + 1 if brk else -1) + 1
        if w.endswith(",") and n_since >= 2 and i < len(ws) - 1 or n_since >= 5 and i < len(ws) - 1:
            brk.append(i)
    caps.append({"text": x["text"], "start_s": words[0]["start_s"], "end_s": words[-1]["end_s"], "words": words, "breaks": brk})
KEYS = ["thirty", "six", "build", "inbox", "projects", "money", "content", "calls", "fixed", "drafts", "overdue", "owes", "deck", "email", "follow-up", "comment", "apps", "chat"]
cap_style = {"look": "saas", "y": 0.72, "fontSize": 88, "max_width": 0.92, "keys": KEYS, "combine_ms": 1200, "hold_ms": 500,
             "y_by_time": [{"from_s": 0, "y": 0.72}, {"from_s": EV["finale"], "y": 0.81}]}
# ---- sfx
SFX = "assets/library/sfx"
sf = []
def sfx(name, at, vol, dur=0.8):
    sf.append({"src": f"{SFX}/{name}.wav", "at_s": round(max(0.0, at), 3), "duration_s": dur, "role": "sfx", "volume": vol})
sfx("boom", EV["burst"] + 0.02, 0.55, 1.2)
for k, dt in enumerate((0.1, 0.2, 0.32, 0.46)):
    sfx("softpop", EV["burst"] + dt, 0.3)
sfx("swish", EV["snap"] - 0.05, 0.3, 0.5)
for dt in (0.05, 0.12, 0.2):
    sfx("softpop", EV["snap"] + dt, 0.28)
sfx("swish", EV["hl"] - 0.02, 0.22, 0.5)
sfx("softpop", EV["hl_jump"], 0.35)
sfx("swish", EV["collapse"], 0.25, 0.5)
for a in [x for R in ROWS for x in R["acts"]]:
    sfx("softpop", a, 0.42)
for o in outs:
    sfx("whoosh", o, 0.2, 0.6)
sfx("whoosh", EV["finale"] - 0.05, 0.22, 0.6)
for k in ("deploy", "email", "tasks", "ledger", "notes", "onechat", "fan", "pill"):
    sfx("swish", EV[k], 0.18, 0.5)
sfx("ding", EV["fixed"] + 0.05, 0.35)
sfx("softpop", EV["draft"], 0.4)
n = 63
for k in range(0, n, 3):
    sfx("tick", EV["typing"][0] + (EV["typing"][1] - EV["typing"][0]) * k / n, 0.14, 0.1)
for i, t in enumerate(EV["count"]):
    sfx("tick", t + 0.05, 0.2, 0.1)
sfx("chime", EV["total"] + 0.05, 0.3, 0.8)
sfx("softpop", EV["overdue"], 0.35)
sfx("ding", EV["followup"] + 0.05, 0.3)
sfx("hit", EV["flash"], 0.22, 0.5)
sfx("whoosh", EV["sweep"], 0.22, 0.6)
for t in EV["type"]:
    sfx("tick", t, 0.28, 0.1)
sfx("ding", EV["post"], 0.3)
music = {"src": "assets/library/music/groove-143.mp3", "at_s": 0, "duration_s": END, "role": "music", "volume": 0.09, "fade_in_s": 0.4, "fade_out_s": 1.8,
         "duck": [{"from_s": x["at"], "to_s": round(x["at"] + x["d"], 2), "gain": 0.6} for x in sched]}
base = {"title": "ITCODLAB /ai - 30 apps, 6 commands, one chat (SaaS UI explainer)", "fps": FPS, "orientation": "portrait", "width": 1080, "height": 1920}
if MONTAGE:
    pieces = [(0.0, 7.4), (11.4, 3.4), (19.9, 2.4), (31.0, 3.4), (38.4, 2.0), (45.6, 2.6), (47.9, 6.1)]
    scenes = [{"id": f"s{i + 1}", "duration_s": d, "template": "saas30", "props": {"t0": a, "end_s": END}, "transition_in": {"type": "cut"}} for i, (a, d) in enumerate(pieces)]
    plan = {**base, "scenes": scenes, "captions": [], "audio": [{"src": "assets/library/music/groove-143.mp3", "at_s": 0, "duration_s": 27.3, "role": "music", "volume": 0.08}], "vignette": 0.0, "grain": False, "audio_target_lufs": -14}
    cum, times = 0.0, []
    keyt = [[0.8, 1.6, 3.2], [], [], [], [], [], []]
    for (a, d), _ in zip(pieces, pieces):
        pass
    want = [0.8, 1.7, 3.0, 3.9, 5.2, 6.5, 12.0, 13.6, 14.4, 20.9, 21.8, 25.9, 31.8, 32.8, 34.0, 38.9, 39.8, 46.3, 47.6, 48.2, 49.0, 49.6, 50.6, 53.2]
    # map timeline moment -> montage time
    cum = 0.0
    mp = []
    for a, d in pieces:
        mp.append((a, a + d, cum))
        cum += d
    for tt in want:
        for a, b, c0 in mp:
            if a <= tt < b:
                times.append(round(c0 + tt - a, 2))
                break
    name, total = "saas30-sample", cum
    spec = {"name": name, "plan": f"{name}-plan.json", "seconds": round(total, 2), "times": times, "cols": 4, "tile_w": 270}
else:
    scenes = [{"id": "s1", "duration_s": END, "template": "saas30", "props": {"end_s": END}, "transition_in": {"type": "cut"}}]
    plan = {**base, "scenes": scenes, "captions": caps, "caption_style": cap_style, "audio": voice + [music] + sf, "audio_target_lufs": -14, "vignette": 0.0, "grain": False}
    name = "saas30-full"
    times = [0.4, 0.9, 1.6, 3.0, 4.0, 5.0, 6.0, 6.7, 9.0, 12.4, 13.0, 14.5, 17.0, 20.2, 21.8, 24.0, 26.2, 29.0, 32.4, 34.2, 36.8, 39.4, 42.0, 46.8, 47.7, 49.0, 49.5, 50.4, 52.0, 53.0, 53.9]
    spec = {"name": name, "plan": f"{name}-plan.json", "seconds": END, "times": times, "cols": 6, "tile_w": 250}
d = Path("trigger/sample")
(d / f"{name}-plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
(d / f"{name}-spec.json").write_text(json.dumps(spec), encoding="utf-8")
print(name, "fps", FPS, "captions", len(caps), "sfx", len(sf), "voice pieces", len(voice))
for x in sched:
    if x["late"] > 0.5:
        print("LATE", x["id"], x["late"], "s after its beat")
print("voice ends", round(prev, 2))
